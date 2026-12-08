import contextlib, io, json, os, socket, sys, tempfile, threading, time, unittest, struct
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch, Mock
from stratum import Session, Job, target, DIFF1, endpoint, Contribution, sha2, DEV_URL, DEV_ADDRESS, scan_work, tls_context

class ProtocolTests(unittest.TestCase):
    def test_header_serialization(self):
        prev=bytes(range(32)); prev_wire=b''.join(prev[i:i+4][::-1] for i in range(0,32,4))
        j=Job('1',prev_wire.hex(),'aa','bb',('01'*32,), '20000000','1d00ffff','12345678',1)
        expected=struct.pack('<I',0x20000000)+prev+sha2(sha2(bytes.fromhex('aa0102bb'))+b'\x01'*32)+struct.pack('<II',0x12345678,0x1d00ffff)
        self.assertEqual(j.prefix(b'\x01',b'\x02'),expected)
        self.assertEqual(j.network_target(),DIFF1)
    def test_targets(self):
        self.assertEqual(target(1),DIFF1); self.assertEqual(target('0.5'),DIFF1*2); self.assertEqual(target(4096),DIFF1//4096)
        with self.assertRaises(ValueError): target(0)
    def test_endpoint(self):
        self.assertEqual(endpoint(DEV_URL),('public-pool.io',14333,True))
        for u in ['stratum2+tcp://host:42','stratum+tls://user:pass@host:42','stratum+tcp://host:42/path']:
            with self.assertRaises(ValueError): endpoint(u)
    def test_default_off_has_no_connection(self):
        with patch('stratum.Session') as cls:
            c=Contribution(False,lambda x:None);c.add_user(100000000);c.batch(Mock(),262144);c.close();cls.assert_not_called()
    def test_developer_budget_and_outage(self):
        with patch('stratum.Session') as cls:
            peer=cls.return_value; peer.ready.return_value=7;peer.new_work.return_value=(7,None,None,b'x'*76,0)
            engine=Mock();engine.scan.side_effect=lambda p,s,c,t,e:(c,None,None,c)
            c=Contribution(True,lambda x:None)
            self.assertEqual(cls.call_args.args[0],DEV_URL);self.assertTrue(cls.call_args.args[1].startswith(DEV_ADDRESS+'.'))
            c.add_user(99*5000);c.batch(engine,262144);self.assertEqual(c.dev,5000);self.assertEqual(c.credit,0)
            c.add_user(99*5000);peer.ready.return_value=None;c.batch(engine,262144);self.assertEqual(c.credit,0)
            peer.ready.return_value=8;c.batch(engine,262144);self.assertEqual(c.dev,5000)
            self.assertLessEqual(99*c.dev,c.user)
    def test_tls_uses_verified_context(self):
        import ssl
        c=ssl.create_default_context();self.assertTrue(c.check_hostname);self.assertEqual(c.verify_mode,ssl.CERT_REQUIRED)
    def test_local_mock_pool(self):
        server=socket.socket();server.bind(('127.0.0.1',0));server.listen(1);server.settimeout(5); port=server.getsockname()[1]; errors=[]; got=[]
        def mock():
            try:
                conn,_=server.accept();conn.settimeout(5)
                with conn,conn.makefile('rb') as f:
                    def reply(m):conn.sendall((json.dumps(m)+'\n').encode())
                    m=json.loads(f.readline());self.assertEqual(m['method'],'mining.subscribe');reply({'id':1,'result':[[], '0102',4],'error':None})
                    m=json.loads(f.readline());self.assertEqual(m['method'],'mining.authorize');self.assertEqual(m['id'],2);self.assertEqual(m['params'],['test.worker','x']);reply({'id':2,'result':True,'error':None})
                    reply({'method':'mining.set_difficulty','params':[1e-12]})
                    reply({'method':'mining.notify','params':['1','00'*32,'aa','bb',[],'20000000','1d00ffff','12345678',True]})
                    m=json.loads(f.readline());self.assertEqual(m['method'],'mining.submit');self.assertEqual(m['id'],4);self.assertEqual(m['params'][0:2],['test.worker','1']);self.assertEqual(m['params'][3:5],['12345678','01020304']);got.append(m);reply({'id':m['id'],'result':True,'error':None});time.sleep(.3)
            except Exception as e:errors.append(e)
        t=threading.Thread(target=mock);t.start();s=Session(f'stratum+tcp://127.0.0.1:{port}','test.worker','x',lambda x:None,'User')
        try:
            until=time.monotonic()+4
            while s.ready() is None and time.monotonic()<until:time.sleep(.02)
            w=s.new_work();self.assertIsNotNone(w);n=0x01020304;s.submit(w,n,sha2(w[3]+struct.pack('<I',n)))
            while not s.accepted and time.monotonic()<until:time.sleep(.02)
            self.assertEqual(s.accepted,1)
        finally:s.close();t.join();server.close()
        self.assertFalse(errors,errors);self.assertEqual(len(got),1)

class StartingDifficultyTransportTests(unittest.TestCase):
    def exercise_connection(self, host, port, suggested, unsupported=False):
        """Actual local TCP transport; public hostname is redirected only in this test."""
        server=socket.socket();server.bind(('127.0.0.1',0));server.listen(1);server.settimeout(4)
        local_port=server.getsockname()[1]
        original_connect=socket.create_connection
        errors=[];requests=[];logs=[];release_easy_job=threading.Event()

        def pool():
            try:
                conn,_=server.accept();conn.settimeout(4)
                with conn,conn.makefile('rb') as stream:
                    def read():
                        m=json.loads(stream.readline());requests.append(m);return m
                    def write(m):conn.sendall((json.dumps(m)+'\n').encode())
                    def notify(ident):
                        write({'method':'mining.notify','params':[ident,'00'*32,'aa','bb',[],
                              '20000000','1d00ffff','12345678',True]})
                    self.assertEqual(read(),{'id':1,'method':'mining.subscribe','params':['NeonTideMiner/0.2.2']})
                    write({'id':1,'result':[[], '0102',4],'error':None})
                    if suggested:
                        self.assertEqual(read(),{'id':3,'method':'mining.suggest_difficulty','params':[1]})
                        # A success or unsupported reply is never authority for
                        # choosing a share target. The next server message is.
                        write({'id':3,'result':not unsupported,
                               'error':[20,'Method not supported',None] if unsupported else None})
                    self.assertEqual(read(),{'id':2,'method':'mining.authorize','params':['test.worker','x']})
                    write({'id':2,'result':True,'error':None})
                    write({'method':'mining.set_difficulty','params':[7]})
                    notify('assigned-seven')
                    self.assertTrue(release_easy_job.wait(4),'client did not observe pool difficulty')
                    write({'method':'mining.set_difficulty','params':[1e-12]})
                    notify('easy-test-job')
                    share=read()
                    self.assertEqual(share['method'],'mining.submit')
                    self.assertEqual(share['id'],4)
                    self.assertEqual(share['params'][0:2],['test.worker','easy-test-job'])
                    # Delayed optional-method errors must not reject share id4.
                    if suggested:
                        write({'id':3,'result':False,'error':[20,'Unsupported',None]})
                    write({'id':share['id'],'result':True,'error':None})
                    time.sleep(.15)
            except BaseException as exc:
                errors.append(exc)

        def redirected(address,timeout):
            self.assertEqual(address,(host.lower(),port))
            return original_connect(('127.0.0.1',local_port),timeout=timeout)

        thread=threading.Thread(target=pool,daemon=True);thread.start()
        session=None
        try:
            with patch('stratum.socket.create_connection',side_effect=redirected):
                session=Session(f'stratum+tcp://{host}:{port}','test.worker','x',logs.append,'User')
                deadline=time.monotonic()+4
                while session.ready() is None and time.monotonic()<deadline:time.sleep(.01)
                self.assertIsNotNone(session.ready())
                work=session.new_work()
                self.assertEqual(work[1].ident,'assigned-seven')
                self.assertEqual(work[1].difficulty,7)
                self.assertEqual(session.accepted,0);self.assertEqual(session.rejected,0)
                release_easy_job.set()
                while (session.job is None or session.job.ident!='easy-test-job') and time.monotonic()<deadline:
                    time.sleep(.01)
                work=session.new_work();self.assertEqual(work[1].difficulty,1e-12)
                nonce=1234
                session.submit(work,nonce,sha2(work[3]+struct.pack('<I',nonce)))
                while not session.accepted and time.monotonic()<deadline:time.sleep(.01)
                self.assertEqual(session.accepted,1)
                self.assertEqual(session.rejected,0)
                session.close()
        finally:
            release_easy_job.set()
            if session:session.close()
            thread.join(timeout=5);server.close()
        self.assertFalse(thread.is_alive())
        self.assertFalse(errors,errors)
        self.assertEqual([m['method'] for m in requests],
                         ['mining.subscribe']+(['mining.suggest_difficulty'] if suggested else [])+
                         ['mining.authorize','mining.submit'])
        self.assertEqual(sum('requested starting share difficulty 1' in line for line in logs),int(suggested))
        self.assertTrue(any('pool assigned share difficulty 7 (applies to next job)' in line for line in logs))

    def test_public_pool_published_ports_request_once_before_authorize(self):
        for port in (3333,4333,13333,14333):
            with self.subTest(port=port):
                self.exercise_connection('PUBLIC-POOL.IO.',port,True,unsupported=port in (4333,13333))

    def test_other_host_does_not_request_difficulty(self):
        self.exercise_connection('other-pool.example',3333,False)

    def test_unpublished_public_pool_port_does_not_request_difficulty(self):
        self.exercise_connection('public-pool.io',3334,False)


class ReleaseRegressionTests(unittest.TestCase):
    def inert_session(self, writer=None):
        # Test state transitions without starting any connection thread.
        with patch('stratum.threading.Thread.start'):
            return Session('stratum+tcp://127.0.0.1:3333','test','x',lambda m:None,'User',writer)

    def notify(self, ident='first', clean=True):
        return {'method':'mining.notify','params':[ident,'00'*32,'aa','bb',[],
                                                  '20000000','1d00ffff','12345678',clean]}

    def ordinary_work(self, session):
        session.message({'id':1,'result':[[], '0102',4],'error':None})
        session.message({'id':2,'result':True,'error':None})
        session.message({'method':'mining.set_difficulty','params':[1e-12]})
        session.message(self.notify())
        work=session.new_work()
        digest=sha2(work[3]+struct.pack('<I',0))
        self.assertGreater(int.from_bytes(digest,'little'),work[1].network_target())
        return work,digest

    def genesis_work(self, session):
        # Published genesis transaction and block hash; no live pool needed.
        cb=('0100000001'+'00'*32+'ffffffff4d'
            '04ffff001d0104455468652054696d65732030332f4a616e2f32303039204368616e'
            '63656c6c6f72206f6e206272696e6b206f66207365636f6e64206261696c6f7574'
            '20666f722062616e6b73ffffffff0100f2052a01000000434104678afdb0fe554827'
            '1967f1a67130b7105cd6a828e03909a67962e0ea1f61deb649f6bc3f4cef38c4f'
            '35504e51ec112de5c384df7ba0b8d578a4c702b6bf11d5fac00000000')
        j=Job('genesis','00'*32,cb,'',(),'00000001','1d00ffff','495fab29',1,
              connection=session.connection)
        prefix=j.prefix(b'',b'')
        digest=sha2(prefix+struct.pack('<I',2083236893))
        self.assertEqual(digest[::-1].hex(),
            '000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f')
        return (session.gen,j,b'',prefix,DIFF1),digest

    def test_clean_false_retains_inflight_share(self):
        session=self.inert_session();work,digest=self.ordinary_work(session)
        session.message(self.notify('second',False))
        session.submit(work,0,digest)
        self.assertEqual(session.out.qsize(),1)
        self.assertEqual(session.out.get_nowait()[2],'first')

    def test_clean_true_expires_ordinary_old_share(self):
        session=self.inert_session();work,digest=self.ordinary_work(session)
        session.message(self.notify('second',True))
        session.submit(work,0,digest)
        self.assertTrue(session.out.empty())

    def test_extranonce_change_expires_previous_work_context(self):
        session=self.inert_session();work,digest=self.ordinary_work(session)
        session.message({'method':'mining.set_extranonce','params':['abcd',4]})
        self.assertIsNone(session.ready())
        self.assertNotEqual(session.connection,work[1].connection)
        session.submit(work,0,digest)
        self.assertTrue(session.out.empty())

    def test_full_target_archived_before_stale_check_and_prioritized(self):
        records=[];session=self.inert_session(lambda r: records.append(r) or '/test/candidate.json')
        work,digest=self.genesis_work(session)
        session.auth=True
        # The genesis job is not in valid_jobs: still try original connection.
        for i in range(512):session.out.put_nowait(('ordinary',i))
        session.submit(work,2083236893,digest)
        self.assertEqual(len(records),1)
        self.assertEqual(records[0]['status'],'network-target-candidate-unconfirmed')
        self.assertEqual(records[0]['header_hex'],(work[3]+struct.pack('<I',2083236893)).hex())
        self.assertEqual(session.block_out.qsize(),1)
        self.assertNotIn('password',records[0])

    def test_disconnected_full_target_is_still_archived(self):
        records=[];session=self.inert_session(lambda r: records.append(r) or '/test/candidate.json')
        work,digest=self.genesis_work(session)
        session.reset()
        session.submit(work,2083236893,digest)
        self.assertEqual(len(records),1)
        self.assertTrue(session.block_out.empty())

    def test_archive_io_failure_still_queues_full_target(self):
        writer=Mock(side_effect=OSError('disk unavailable'))
        session=self.inert_session(writer);work,digest=self.genesis_work(session)
        session.auth=True
        session.submit(work,2083236893,digest)
        self.assertEqual(session.block_out.qsize(),1)

    def test_bad_digest_never_saved_or_submitted(self):
        writer=Mock();session=self.inert_session(writer);work,_=self.genesis_work(session)
        with self.assertRaisesRegex(RuntimeError,'verification'):
            session.submit(work,2083236893,b'\0'*32)
        writer.assert_not_called();self.assertTrue(session.block_out.empty())

    def test_malformed_messages_are_rejected_without_attribute_errors(self):
        session=self.inert_session()
        for message in ([], None, True, 42, {'id':[]}, {'id':{}},
                        {'method':'mining.notify','params':{}},
                        {'method':'mining.set_difficulty','params':[True]},
                        {'method':'mining.set_extranonce','params':['ab',True]}):
            with self.subTest(message=message),self.assertRaises(ValueError):
                session.message(message)

    def test_compact_target_bounds(self):
        base=Job('t','00'*32,'','',(),'00000001','1d00ffff','495fab29',1)
        from dataclasses import replace
        for bits in ('00000000','01003456','1d80ffff','23000001'):
            with self.subTest(bits=bits),self.assertRaises(ValueError):
                replace(base,bits=bits).network_target()
        self.assertEqual(replace(base,bits='21000080').network_target(),1<<247)

    def test_stop_request_preserves_returned_hit(self):
        stop=threading.Event();peer=Mock();peer.valid_work.return_value=True
        job=Mock(ident='j');work=(7,job,b'',b'x'*76,DIFF1)
        engine=Mock()
        def complete(*args):
            stop.set()
            return 3,2,b'd'*32,0
        engine.scan.side_effect=complete
        self.assertEqual(scan_work(peer,engine,work,0,100,stop),3)
        peer.submit.assert_called_once_with(work,2,b'd'*32)
        self.assertEqual(engine.scan.call_count,1)

    def test_invalid_scanner_progress_stops(self):
        engine=Mock();engine.scan.return_value=(0,None,None,0)
        with self.assertRaisesRegex(RuntimeError,'invalid progress'):
            scan_work(Mock(),engine,(1,Mock(),b'',b'x'*76,DIFF1),0,10)

    def test_frozen_tls_requires_bundled_certificate_store(self):
        with patch.dict(sys.modules,{'certifi':None}),patch.object(sys,'frozen',True,create=True):
            with self.assertRaisesRegex(RuntimeError,'certificate store'):
                tls_context()

    def test_tls_context_validates_chain_and_hostname(self):
        import ssl
        context=tls_context()
        self.assertTrue(context.check_hostname)
        self.assertEqual(context.verify_mode,ssl.CERT_REQUIRED)
        self.assertGreater(context.cert_store_stats()['x509_ca'],0)

    def test_report_serializes_parallel_lines_and_private_candidate_file(self):
        from miner import Report
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            report=Report(tmp,'pool-mine')
            with ThreadPoolExecutor(max_workers=8) as workers:
                list(workers.map(lambda i:report.emit('line-'+str(i)),range(200)))
            path=report.save_pool_candidate({'status':'unconfirmed','header_hex':'00'*80})
            report.close();report.close()
            lines=report.path.read_text().splitlines()
            self.assertEqual(len(set(lines[:-1])),200)
            self.assertEqual(json.loads(path.read_text())['status'],'unconfirmed')
            self.assertEqual(path.stat().st_mode & 0o777,0o600)

    def test_pool_check_does_not_hold_awake_or_mine(self):
        import stratum
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()), \
                patch('stratum.Session') as cls,patch('keep_awake.during_work') as awake:
            cls.return_value.ready.return_value=5
            self.assertEqual(stratum.main(['pool-check','--url','stratum+tcp://localhost:3333',
                                          '--user','test','--output-dir',tmp]),0)
            awake.assert_not_called()
            cls.return_value.new_work.assert_not_called()


if __name__=='__main__': unittest.main()
