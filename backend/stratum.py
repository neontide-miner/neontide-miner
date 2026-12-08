"""Stratum V1 client with exact share verification and explicit developer work."""
import argparse, hashlib, json, os, queue, secrets, socket, ssl, struct, sys, threading, time
from decimal import Decimal
from fractions import Fraction
from dataclasses import dataclass, replace
from contextlib import nullcontext
from urllib.parse import urlsplit
from concurrent.futures import ThreadPoolExecutor

DEV_ADDRESS = 'bc1qfg5pgypg6ndnpzfzkt6ydkvsu44lx2as2aa6nn'
DEV_URL = 'stratum+tls://public-pool.io:14333'
DIFF1 = 0xffff << 208
PUBLIC_POOL_V1_PORTS = frozenset((3333, 4333, 13333, 14333))

def sha2(x): return hashlib.sha256(hashlib.sha256(x).digest()).digest()
def target(d):
    value=Decimal(str(d))
    if not value.is_finite() or not Decimal("1e-20") <= value <= Decimal("1e30"): raise ValueError("invalid share difficulty")
    f = Fraction(value)
    return min((1<<256)-1, int(DIFF1/f))

def hx(s, size=None):
    if not isinstance(s,str) or len(s)%2 or len(s)>2_000_000: raise ValueError('invalid hex')
    b=bytes.fromhex(s)
    if len(s)!=2*len(b) or (size is not None and len(b)!=size): raise ValueError('invalid hex length')
    return b

def endpoint(url):
    p=urlsplit(url)
    if p.scheme not in ('stratum+tcp','stratum+tls','stratum+ssl') or not p.hostname or not p.port or p.username or p.password or p.path or p.query or p.fragment:
        raise ValueError('Use stratum+tcp://host:port or stratum+tls://host:port; native Stratum V2 is not supported')
    return p.hostname,p.port,p.scheme!='stratum+tcp'

@dataclass(frozen=True)
class Job:
    ident: str; prev: str; cb1: str; cb2: str; branches: tuple; version: str; bits: str; ntime: str; difficulty: object
    extra1: bytes = b''; connection: int = 0
    def prefix(self, extra1, extra2):
        root=sha2(hx(self.cb1)+extra1+extra2+hx(self.cb2))
        for b in self.branches: root=sha2(root+hx(b,32))
        prev=hx(self.prev,32)
        return hx(self.version,4)[::-1]+b''.join(prev[i:i+4][::-1] for i in range(0,32,4))+root+hx(self.ntime,4)[::-1]+hx(self.bits,4)[::-1]
    def network_target(self):
        n=int.from_bytes(hx(self.bits,4),'big'); exp=n>>24; mant=n&0x7fffff
        if not mant or n&0x800000: raise ValueError('invalid block bits')
        value=mant << (8*(exp-3)) if exp>=3 else mant >> (8*(3-exp))
        if not 0<value<1<<256: raise ValueError('invalid block target')
        return value

def tls_context():
    """The frozen app carries its CA bundle; never disable certificate checks."""
    try:
        import certifi
    except ImportError:
        if getattr(sys, 'frozen', False):
            raise RuntimeError('Bundled TLS certificate store is missing') from None
        return ssl.create_default_context()
    return ssl.create_default_context(cafile=certifi.where())


class Session:
    def __init__(self, url, user, password, emit, label, candidate_writer=None):
        self.host, self.port, self.tls = endpoint(url)
        self.user, self.password, self.label = user, password, label
        self.stop = threading.Event()
        self.emit = lambda message: emit(message) if not self.stop.is_set() else None
        self.candidate_writer = candidate_writer
        self.lock = threading.RLock()
        self.job = None
        self.gen = self.connection = 0
        self.auth = False
        self.extra1 = b''
        self.size = self.counter = 0
        self.diff = 1
        # Job IDs remain valid until clean_jobs=true, set_extranonce or reconnect.
        self.valid_jobs = {}
        self.out = queue.Queue(maxsize=512)
        # Reserve separate capacity so ordinary shares cannot displace a block.
        self.block_out = queue.Queue(maxsize=64)
        self.accepted = self.rejected = 0
        self.best = 0
        self.pending = {}
        self.socket = None
        self.thread = threading.Thread(target=self.loop, daemon=True)
        self.thread.start()

    def ready(self):
        with self.lock:
            return self.gen if self.auth and self.job and self.size else None

    def valid_work(self, gen, ident):
        with self.lock:
            return self.auth and self.valid_jobs.get(ident) == gen

    def new_work(self):
        with self.lock:
            if not self.auth or not self.job or not self.size:
                return None
            if self.counter >= 1 << (8 * self.size):
                raise RuntimeError('Pool extranonce space exhausted; reconnect before continuing')
            ex = self.counter.to_bytes(self.size, 'big')
            self.counter += 1
            j = replace(self.job, extra1=self.extra1, connection=self.connection)
            return (self.gen, j, ex, j.prefix(self.extra1, ex),
                    max(target(j.difficulty), j.network_target()))

    def submit(self, work, nonce, digest):
        gen, j, ex, prefix, t = work
        header = prefix + struct.pack('<I', nonce)
        if sha2(header) != digest or int.from_bytes(digest, 'little') > t:
            raise RuntimeError('independent share verification failed')
        v = int.from_bytes(digest, 'little')
        diff = DIFF1 / max(1, v)
        block = v <= j.network_target()
        if block:
            # Archive before local freshness checks: a completed hash is not lost
            # because clean_jobs or a connection reset raced the scanner.
            self.emit(f'{self.label}: full network-target candidate; pool acceptance is not chain confirmation')
            record = {
                'schema': 1, 'status': 'network-target-candidate-unconfirmed',
                'owner': self.label, 'pool_host': self.host, 'pool_port': self.port,
                'header_hex': header.hex(), 'block_hash': digest[::-1].hex(),
                'network_target_hex': format(j.network_target(), '064x'),
                'job_id': j.ident, 'nonce': nonce, 'ntime': j.ntime,
                'extranonce1': j.extra1.hex(), 'extranonce2': ex.hex(),
                'coinbase_hex': (hx(j.cb1) + j.extra1 + ex + hx(j.cb2)).hex(),
                'merkle_branches': list(j.branches), 'connection': j.connection,
                'note': 'Header evidence only; full block transactions must come from the pool.'}
            if self.candidate_writer is not None:
                try:
                    path = self.candidate_writer(record)
                    self.emit(f'{self.label}: candidate saved: {path}')
                except OSError as exc:
                    # Transmission still takes priority if local storage fails.
                    self.emit(f'{self.label}: candidate archive failed ({type(exc).__name__}); attempting submission')
        with self.lock:
            same_connection = self.auth and j.connection == self.connection
            current = same_connection and self.valid_jobs.get(j.ident) == gen
            if not current and not (block and same_connection):
                if block:
                    self.emit(self.label + ': candidate cannot be sent on the original pool connection')
                return
            self.best = max(self.best, diff)
        item = (gen, j.connection, j.ident, ex.hex(), j.ntime,
                struct.pack('>I', nonce).hex(), diff, block)
        try:
            (self.block_out if block else self.out).put_nowait(item)
        except queue.Full:
            if block:
                raise RuntimeError('Full-target submission queue is full; check the candidate archive messages')
            self.emit(self.label + ': submission queue full; ordinary share not sent')

    def reset(self):
        with self.lock:
            self.gen += 1
            self.connection += 1
            self.auth = False
            self.job = None
            self.size = 0
            self.diff = 1
            self.valid_jobs.clear()
            self.pending.clear()

    def message(self, m):
        if not isinstance(m, dict):
            raise ValueError('pool message must be an object')
        with self.lock:
            method, p, ident = m.get('method'), m.get('params', []), m.get('id')
            if method is not None and not isinstance(p, list):
                raise ValueError('pool params must be an array')
            if ident is not None and type(ident) not in (str, int):
                raise ValueError('invalid pool response id')
            if method == 'mining.set_difficulty':
                if len(p) != 1 or type(p[0]) is bool:
                    raise ValueError('invalid difficulty message')
                target(p[0])
                self.diff = p[0]
                self.emit(f'{self.label}: pool assigned share difficulty {Decimal(str(p[0])):g} (applies to next job)')
            elif method == 'mining.set_extranonce':
                if len(p) != 2:
                    raise ValueError('invalid extranonce message')
                self.set_extra(p[0], p[1])
                self.connection += 1
                self.job = None
                self.gen += 1
                self.valid_jobs.clear()
            elif method == 'mining.notify':
                if (len(p) != 9 or type(p[8]) is not bool or not isinstance(p[4], list)
                        or len(p[4]) > 64 or not isinstance(p[0], str) or not 1 <= len(p[0]) <= 256):
                    raise ValueError('invalid mining.notify')
                j = Job(p[0], p[1], p[2], p[3], tuple(p[4]), p[5], p[6], p[7], self.diff)
                j.prefix(b'', b'')
                j.network_target()
                if p[8]:
                    self.valid_jobs.clear()
                if len(self.valid_jobs) >= 4096 and j.ident not in self.valid_jobs:
                    raise ConnectionError('too many unexpired pool jobs')
                self.gen += 1
                self.valid_jobs[j.ident] = self.gen
                self.job = j
            elif method == 'client.reconnect':
                raise ConnectionError('server requested reconnect; original endpoint retained')
            elif ident == 1:
                result = m.get('result')
                if m.get('error') or not isinstance(result, list) or len(result) != 3:
                    raise ConnectionError('subscribe rejected')
                self.set_extra(result[1], result[2])
            elif ident == 2:
                if m.get('result') is not True or m.get('error'):
                    raise ConnectionError('authorization rejected')
                self.auth = True
                self.emit(self.label + ': authorized')
            elif ident == 3:
                # Optional suggestion acknowledgement, including unsupported.
                # Only mining.set_difficulty changes the work target.
                pass
            elif ident in self.pending:
                diff = self.pending.pop(ident)
                if m.get('result') is True and not m.get('error'):
                    self.accepted += 1
                    status = 'accepted'
                else:
                    self.rejected += 1
                    status = 'rejected'
                self.emit(f'{self.label}: share {status} | difficulty {diff:.6g} | accepted {self.accepted} rejected {self.rejected}')

    def set_extra(self, ex, size):
        if type(size) is not int or not 1 <= size <= 16:
            raise ValueError('invalid extranonce size')
        self.extra1 = hx(ex)
        self.size = size
        self.counter = secrets.randbelow(1 << (8 * size - 1))

    def loop(self):
        while not self.stop.is_set():
            self.reset()
            s = None
            try:
                s = socket.create_connection((self.host, self.port), timeout=8)
                if self.tls:
                    s = tls_context().wrap_socket(s, server_hostname=self.host)
                s.settimeout(.25)
                with self.lock:
                    self.socket = s
                def send(ident, method, params):
                    s.sendall((json.dumps(dict(id=ident, method=method, params=params),
                                          separators=(',', ':')) + '\n').encode())
                send(1, 'mining.subscribe', ['NeonTideMiner/0.2.2'])
                if self.host.lower().rstrip('.') == 'public-pool.io' and self.port in PUBLIC_POOL_V1_PORTS:
                    # Public Pool's first suggestion must precede authorization
                    # to avoid its high default starting difficulty for CPUs.
                    send(3, 'mining.suggest_difficulty', [1])
                    self.emit(self.label + ': requested starting share difficulty 1 from Public Pool; awaiting pool assignment')
                send(2, 'mining.authorize', [self.user, self.password])
                nextid, buf, last = 4, b'', time.monotonic()
                while not self.stop.is_set():
                    for _ in range(32):
                        try:
                            item = self.block_out.get_nowait()
                        except queue.Empty:
                            try:
                                item = self.out.get_nowait()
                            except queue.Empty:
                                break
                        gen, connection, job, ex, nt, nonce, diff, block = item
                        with self.lock:
                            if not self.auth or connection != self.connection:
                                continue
                            if not block and self.valid_jobs.get(job) != gen:
                                continue
                            if len(self.pending) >= (576 if block else 512):
                                raise ConnectionError('too many unanswered shares')
                            self.pending[nextid] = diff
                        send(nextid, 'mining.submit', [self.user, job, ex, nt, nonce])
                        nextid += 1
                    try:
                        data = s.recv(65536)
                    except (socket.timeout, ssl.SSLWantReadError):
                        if time.monotonic() - last > 120:
                            raise ConnectionError('pool silent')
                        continue
                    if not data:
                        raise ConnectionError('pool disconnected')
                    last = time.monotonic()
                    buf += data
                    if len(buf) > 2_000_000:
                        raise ValueError('oversized pool message')
                    while b'\n' in buf:
                        line, buf = buf.split(b'\n', 1)
                        if line.strip():
                            self.message(json.loads(line))
            except (OSError, ValueError, KeyError, IndexError, TypeError, ArithmeticError, RuntimeError) as exc:
                if not self.stop.is_set():
                    self.emit(self.label + ': connection unavailable; retrying in 5s (' + type(exc).__name__ + ')')
            finally:
                with self.lock:
                    self.socket = None
                self.reset()
                if s:
                    s.close()
            self.stop.wait(5)

    def drain(self, seconds=2):
        until = time.monotonic() + seconds
        while time.monotonic() < until:
            with self.lock:
                pending = bool(self.pending)
            if self.out.empty() and self.block_out.empty() and not pending:
                break
            time.sleep(.05)

    def close(self):
        self.stop.set()
        with self.lock:
            s = self.socket
        if s is not None:
            try:
                s.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
        self.thread.join(timeout=10)

class Contribution:
    """Single scheduler, conservative upper-bound 1%; no debt across unavailable jobs."""
    def __init__(self, enabled, emit, candidate_writer=None):
        self.peer=Session(DEV_URL,DEV_ADDRESS+'.neontide-'+secrets.token_hex(4),'x',emit,'Developer',candidate_writer) if enabled else None
        self.user=0; self.dev=0; self.credit=0; self.generation=None
    def observe(self):
        g=self.peer.ready() if self.peer else None
        if g is None or g!=self.generation: self.credit=0
        self.generation=g
        return g
    def add_user(self,n):
        self.user+=n
        if self.observe() is not None: self.credit=min(self.credit+n,99*262144)
    def batch(self,engine,chunk):
        if self.observe() is None: return
        count=min(chunk,262144,self.credit//99)
        if count<4096: return
        work=self.peer.new_work()
        if not work or work[0]!=self.generation: self.credit=0; return
        self.credit-=99*count; self.dev+=count # charge all reserved hashes, including speculative lanes
        assert 99*self.dev<=self.user
        n,nonce,digest,_=engine.scan(work[3],0,count,work[4],True)
        if nonce is not None: self.peer.submit(work,nonce,digest)
    def close(self):
        if self.peer:
            self.peer.drain()
            self.peer.close()

def scan_work(peer,engine,w,start,count,stop=None):
    done=0
    while done<count and (stop is None or not stop.is_set()):
        n,nonce,digest,_=engine.scan(w[3],start+done,count-done,w[4],True)
        if not 0<n<=count-done: raise RuntimeError('scanner made invalid progress')
        done+=n
        # A stop request must not discard a hit from an already running scan.
        if nonce is not None: peer.submit(w,nonce,digest)
        if not peer.valid_work(w[0],w[1].ident): break
    return done

def main(argv):
    from miner import stop_on_sigint, Report
    from keep_awake import during_work
    from engine import NativeEngine,ensure_built
    p=argparse.ArgumentParser(allow_abbrev=False); p.add_argument('mode',choices=['pool-check','pool-mine']); p.add_argument('--url',required=True); p.add_argument('--user',required=True); p.add_argument('--password-env',action='store_true'); p.add_argument('--threads',type=int,default=1); p.add_argument('--lanes',type=int,choices=[1,4],default=4); p.add_argument('--seconds',type=float); p.add_argument('--developer-work',action='store_true'); p.add_argument('--output-dir',required=True)
    a=p.parse_args(argv); endpoint(a.url)
    if not a.user.strip() or not 1<=a.threads<=64 or (a.seconds is not None and not 0<a.seconds<1e9): p.error('invalid configuration')
    r=Report(a.output_dir,a.mode); user=None; fee=None
    try:
        if a.mode=='pool-mine':
            ensure_built(); from test_runner import command
            r.command(command('engine','--lanes',str(a.lanes))); r.command(command('parallel'))
            e=NativeEngine(a.lanes); r.emit('Backend: '+e.backend)
        with stop_on_sigint() as stop, (during_work() if a.mode=='pool-mine' else nullcontext()):
            user=Session(a.url,a.user,os.environ.get('NEONTIDE_POOL_PASSWORD','x') if a.password_env else 'x',r.emit,'User',r.save_pool_candidate)
            if a.mode=='pool-check':
                deadline=time.monotonic()+20
                while not stop.is_set() and time.monotonic()<deadline:
                    if user.ready() is not None: r.emit('Pool connection authorized; job received. No mining performed.'); return 0
                    stop.wait(.1)
                raise RuntimeError('Pool check timed out')
            fee=Contribution(a.developer_work,r.emit,r.save_pool_candidate); r.emit('Developer work: '+('up to 1% to Public Pool PPLNS; separate rewards' if a.developer_work else 'off'))
            begin=last=time.monotonic(); end=begin+a.seconds if a.seconds else float('inf')
            with ThreadPoolExecutor(max_workers=a.threads) as pool:
                work=None; nonce=0
                while not stop.is_set() and time.monotonic()<end:
                    g=user.ready()
                    if g is None: fee.credit=0; stop.wait(.1); continue
                    if work is None or work[0]!=g or nonce>=2**32: work=user.new_work(); nonce=0
                    if not work: stop.wait(.1); continue
                    jobs=[]
                    for _ in range(a.threads):
                        count=min(262144,2**32-nonce)
                        if count<=0: break
                        jobs.append(pool.submit(scan_work,user,e,work,nonce,count,stop)); nonce+=count
                    fee.add_user(sum(f.result() for f in jobs))
                    if user.ready()==g and not stop.is_set(): fee.batch(e,262144)
                    else: fee.credit=0
                    now=time.monotonic()
                    if now-last>=5:
                        r.emit(f'POOL_STATS {fee.user} {fee.dev} {fee.user/(now-begin):.0f} {user.accepted} {user.rejected} {user.best:.6g}')
                        last=now
            # Give the network thread a bounded chance to transmit final queued shares.
            user.drain()
            r.emit(f'POOL_STATS {fee.user} {fee.dev} {fee.user/max(.001,time.monotonic()-begin):.0f} {user.accepted} {user.rejected} {user.best:.6g}')
            if not stop.is_set() and fee.user==0: raise RuntimeError('No hashes completed; the pool did not supply usable work')
            return 130 if stop.is_set() else 0
    finally:
        if fee: fee.close()
        if user:
            user.drain()
            user.close()
        r.close()
