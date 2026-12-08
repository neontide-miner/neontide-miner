import SwiftUI
import AppKit
import Foundation
import Darwin
import Combine

// This is the disclosed recipient of the OPTIONAL developer work allocation.
// It is never used as the miner's default payout address.
private let publicSoloURL = "stratum+tls://public-pool.io:4333"
private let publicPPLNSURL = "stratum+tls://public-pool.io:14333"
private let braiinsURL = "stratum+tls://stratum.braiins.com:3443"

private let developerRewardAddress = "bc1qfg5pgypg6ndnpzfzkt6ydkvsu44lx2as2aa6nn"

// A worker is a concurrent CPU hashing thread, not a pinned physical core.
private enum CPUAllocation {
    static func maximum(_ available: Int) -> Int { min(64, max(1, available)) }
    static func clamp(_ count: Int, maximum: Int) -> Int { min(maximum, max(1, count)) }
    static func light(_ maximum: Int) -> Int { max(1, maximum / 4) }
    static func balanced(_ maximum: Int) -> Int { max(1, maximum / 2) }
    static func initial(saved: Int, maximum: Int) -> Int {
        saved > 0 ? clamp(saved, maximum: maximum) : balanced(maximum)
    }
}

private enum MinerJob: String {
    case check = "Check connection"
    case selftest = "Self-test"
    case benchmark = "Benchmark"
    case mine = "Mining"

    var command: String {
        switch self {
        case .check: return "check"
        case .selftest: return "selftest"
        case .benchmark: return "benchmark"
        case .mine: return "mine"
        }
    }
}

private enum MiningDuration: String, CaseIterable, Identifiable {
    case tenMinutes = "10-minute test"
    case continuous = "Continuous"
    var id: String { rawValue }
}

// Pipe reads can split a UTF-8 scalar. Retain its unfinished bytes for the next
// read; replace malformed bytes without dropping the rest of the log.
private struct UTF8StreamDecoder {
    private var carry = Data()

    mutating func decode(_ data: Data, final: Bool = false) -> String {
        carry.append(data)
        let bytes = [UInt8](carry)
        guard !bytes.isEmpty else { return "" }
        if final {
            carry.removeAll(keepingCapacity: true)
            return String(decoding: bytes, as: UTF8.self)
        }
        var start = bytes.count - 1
        var continuationCount = 0
        while start >= 0 && (bytes[start] & 0xC0) == 0x80 && continuationCount < 3 {
            start -= 1
            continuationCount += 1
        }
        var completeCount = bytes.count
        if start >= 0 {
            let first = bytes[start]
            let expected = (0xC2...0xDF).contains(first) ? 2
                : (0xE0...0xEF).contains(first) ? 3
                : (0xF0...0xF4).contains(first) ? 4 : 1
            if expected > 1 && bytes.count - start < expected { completeCount = start }
        }
        let output = String(decoding: bytes.prefix(completeCount), as: UTF8.self)
        carry = Data(bytes.dropFirst(completeCount))
        return output
    }
}

@MainActor
private final class MinerController: ObservableObject {
    // Keep session UI state in the existing observable model so command-line
    // builds do not require the newer SwiftUIMacros.StateMacro plugin.
    @Published var advanced = false
    @Published var followLog = true
    @Published var showLogs = false

    @Published var nodeDirectory: String {
        didSet { UserDefaults.standard.set(nodeDirectory, forKey: "nodeDirectory") }
    }
    @Published var cookiePath: String {
        didSet { UserDefaults.standard.set(cookiePath, forKey: "cookiePath") }
    }
    @Published var rpcPort: String {
        didSet { UserDefaults.standard.set(rpcPort, forKey: "rpcPort") }
    }
    @Published var payoutAddress: String {
        didSet { UserDefaults.standard.set(payoutAddress, forKey: "payoutAddress") }
    }
    @Published var connectionMode = "pool" { didSet { UserDefaults.standard.set(connectionMode, forKey: "connectionMode") } }
    @Published var poolURL = "stratum+tls://public-pool.io:4333" { didSet { UserDefaults.standard.set(poolURL, forKey: "poolURL") } }
    @Published var poolUser = "" { didSet { UserDefaults.standard.set(poolUser, forKey: "poolUser") } }
    @Published var poolPassword = "x"
    @Published private(set) var poolStats = "No share data yet"
    @Published var developerFeeEnabled: Bool {
        didSet { UserDefaults.standard.set(developerFeeEnabled, forKey: "developerWorkEnabledV2") }
    }
    @Published var workers: Int {
        didSet { UserDefaults.standard.set(workers, forKey: "workers") }
    }
    @Published var lanes: Int {
        didSet { UserDefaults.standard.set(lanes, forKey: "lanes") }
    }
    @Published var duration: MiningDuration {
        didSet { UserDefaults.standard.set(duration.rawValue, forKey: "duration") }
    }
    @Published private(set) var isRunning = false
    @Published private(set) var isStopping = false
    @Published private(set) var activeJob: MinerJob?
    @Published private(set) var statusTitle = "Ready when you are"
    @Published private(set) var statusDetail = "Choose a pool, enter your own receiving address, and start when ready."
    @Published private(set) var errorMessage: String?
    @Published private(set) var console = "NeonTide Miner · beta\nNo task has started.\n"
    @Published private(set) var consoleRevision = 0
    @Published private(set) var hashes: UInt64 = 0
    @Published private(set) var hashesPerSecond: Double?
    @Published private(set) var workHeight: Int?
    @Published private(set) var backend = "Native ARM SHA2"
    @Published private(set) var nodeHeight: Int?
    @Published private(set) var nodePeers: Int?
    @Published private(set) var nodeSyncing: Bool?
    @Published private(set) var blockMessage: String?
    @Published private(set) var lastReport: URL?
    @Published private(set) var acceptedShares: UInt64 = 0

    let maximumWorkers = CPUAllocation.maximum(ProcessInfo.processInfo.activeProcessorCount)
    let reportsDirectory: URL
    private var process: Process?
    private var outputPipe: Pipe?
    private var sessionLog: FileHandle?
    private var sessionLogFailed = false
    private var sessionID = UUID()
    private var pendingLine = ""
    private var outputEnded = false
    private var exitInformation: (Int32, Process.TerminationReason)?
    private var quitAfterStop = false
    private var thermalStop = false
    private let consoleLimit = 120_000

    init() {
        let defaults = UserDefaults.standard
        let home = FileManager.default.homeDirectoryForCurrentUser
        nodeDirectory = defaults.string(forKey: "nodeDirectory")
            ?? home.appendingPathComponent("Library/Application Support/Bitcoin").path
        cookiePath = defaults.string(forKey: "cookiePath") ?? ""
        rpcPort = defaults.string(forKey: "rpcPort") ?? "8332"
        payoutAddress = defaults.string(forKey: "payoutAddress") ?? ""
        let savedMode = defaults.string(forKey: "connectionMode") ?? "pool"
        connectionMode = savedMode == "node" ? "node" : savedMode == "pool" ? "pool" : "custom"
        poolURL = defaults.string(forKey: "poolURL") ?? "stratum+tls://public-pool.io:4333"
        poolUser = defaults.string(forKey: "poolUser") ?? ""
        // New users see the default-on setting and must confirm before mining.
        developerFeeEnabled = defaults.object(forKey: "developerWorkEnabledV2") as? Bool ?? true
        let savedWorkers = defaults.integer(forKey: "workers")
        let availableWorkers = CPUAllocation.maximum(ProcessInfo.processInfo.activeProcessorCount)
        workers = CPUAllocation.initial(saved: savedWorkers, maximum: availableWorkers)
        lanes = defaults.integer(forKey: "lanes") == 1 ? 1 : 4
        duration = MiningDuration(rawValue: defaults.string(forKey: "duration") ?? "") ?? .tenMinutes
        reportsDirectory = home.appendingPathComponent("Library/Application Support/NeonTideMiner/runs", isDirectory: true)
        // Initialize thermal-state notifications before the view subscribes.
        _ = ProcessInfo.processInfo.thermalState
    }

    var trimmedAddress: String { payoutAddress.trimmingCharacters(in: .whitespacesAndNewlines) }

    var nodeSummary: String {
        guard let height = nodeHeight else { return "Not checked in this session" }
        let sync = nodeSyncing == true ? "Syncing" : nodeSyncing == false ? "Synced" : "Connected"
        let peers = nodePeers.map { " · \($0) peers" } ?? ""
        return "\(sync) · height \(height.formatted())\(peers)"
    }

    var rateDescription: String {
        guard let rate = hashesPerSecond else { return "—" }
        return String(format: "%.2f", rate / 1_000_000)
    }

    func chooseNodeDirectory() {
        guard !isRunning else { return }
        let panel = NSOpenPanel()
        panel.title = "Choose your Bitcoin Core data folder"
        panel.message = "Select the folder containing bitcoin.conf, blocks and chainstate."
        panel.canChooseDirectories = true
        panel.canChooseFiles = false
        panel.allowsMultipleSelection = false
        panel.directoryURL = URL(fileURLWithPath: expanded(nodeDirectory), isDirectory: true)
        if panel.runModal() == .OK, let url = panel.url { nodeDirectory = url.path }
    }

    func chooseCookie() {
        guard !isRunning else { return }
        let panel = NSOpenPanel()
        panel.title = "Choose the node's RPC cookie"
        panel.message = "Usually .cookie inside the Bitcoin Core data folder. Its contents stay local."
        panel.canChooseDirectories = false
        panel.canChooseFiles = true
        panel.allowsMultipleSelection = false
        panel.showsHiddenFiles = true
        panel.directoryURL = URL(fileURLWithPath: expanded(nodeDirectory), isDirectory: true)
        if panel.runModal() == .OK, let url = panel.url { cookiePath = url.path }
    }

    func openReports() {
        do {
            try FileManager.default.createDirectory(at: reportsDirectory, withIntermediateDirectories: true)
            NSWorkspace.shared.open(reportsDirectory)
        } catch { showError("Could not open the reports folder: \(error.localizedDescription)") }
    }

    func revealReport() {
        guard let report = lastReport, FileManager.default.fileExists(atPath: report.path) else {
            openReports()
            return
        }
        NSWorkspace.shared.activateFileViewerSelecting([report])
    }

    func clearConsole() {
        console = ""
        consoleRevision += 1
    }

    func start(_ job: MinerJob) {
        guard !isRunning else { return }
        errorMessage = nil
        let helper = Bundle.main.bundleURL.appendingPathComponent("Contents/Helpers/miner-helper/miner-helper")
        guard FileManager.default.isExecutableFile(atPath: helper.path) else {
            showError("The bundled mining helper is missing or is not executable. Use the complete built NeonTide Miner app, including its Contents/Helpers folder.")
            return
        }
        if job == .mine || job == .benchmark {
            guard !thermalUnsafe else {
                showError("Your Mac reports serious or critical thermal pressure. Let it cool before starting.")
                return
            }
            guard (1...maximumWorkers).contains(workers) else {
                showError("Choose a CPU worker count from 1 to \(maximumWorkers).")
                return
            }
        }
        let poolMode = connectionMode != "node" && (job == .check || job == .mine)
        var arguments = [poolMode ? (job == .mine ? "pool-mine" : "pool-check") : job.command]
        if poolMode {
            let name = poolUser.trimmingCharacters(in: .whitespacesAndNewlines)
            let endpoint = poolURL.trimmingCharacters(in: .whitespacesAndNewlines)
            guard !name.isEmpty, !endpoint.isEmpty else { showError("Enter pool URL and worker username."); return }
            guard let url = URLComponents(string: endpoint),
                  ["stratum+tcp", "stratum+tls", "stratum+ssl"].contains(url.scheme ?? ""),
                  let host = url.host, !host.isEmpty,
                  let port = url.port, (1...65535).contains(port),
                  url.user == nil, url.password == nil, url.path.isEmpty,
                  url.query == nil, url.fragment == nil else {
                showError("Enter a Stratum V1 endpoint such as stratum+tls://host:port. Put the worker name and password in their own fields.")
                return
            }
            arguments += ["--url", endpoint, "--user", name, "--password-env"]
        } else if job == .check || job == .mine {
            guard let port = Int(rpcPort), (1...65535).contains(port) else {
                showError("Enter an RPC port between 1 and 65535. Bitcoin mainnet normally uses 8332.")
                return
            }
            let folder = expanded(nodeDirectory)
            var isDirectory: ObjCBool = false
            guard !folder.isEmpty,
                  FileManager.default.fileExists(atPath: folder, isDirectory: &isDirectory),
                  isDirectory.boolValue else {
                showError("The Bitcoin Core folder cannot be found. Choose its current location, and check that any external drive is connected.")
                return
            }
            arguments += ["--chain", "main", "--datadir", folder, "--port", String(port)]
            if !cookiePath.isEmpty { arguments += ["--cookie", expanded(cookiePath)] }
            if !trimmedAddress.isEmpty { arguments += ["--address", trimmedAddress] }

        }
        if job == .mine {
            guard poolMode || !trimmedAddress.isEmpty else {
                showError("Enter your public Bitcoin receiving address before starting the miner.")
                return
            }
            arguments += ["--threads", String(workers), "--lanes", String(lanes)]
            if !poolMode { arguments += ["--chunk", "262144"] }
            if developerFeeEnabled { arguments.append("--developer-work") }
            if duration == .tenMinutes { arguments += ["--seconds", "600"] }
        } else if job == .selftest {
            arguments += ["--lanes", String(lanes)]
        } else if job == .benchmark {
            arguments += ["--threads", String(workers), "--lanes", "1", "4"]
        }
        if job == .mine {
            let alert = NSAlert()
            alert.messageText = "Start Bitcoin mining?"
            let contribution = developerFeeEnabled
                ? "Up to 1% of counted work goes to Public Pool PPLNS for the developer at \(developerRewardAddress). Rewards on that separate work belong to the developer. Cancel to turn this off."
                : "Developer contribution is off. All work goes to your chosen pool or node."
            alert.informativeText = "Mining uses electricity and can heat your Mac. Rewards are not guaranteed; CPU mining is unlikely to be profitable. \(workers) CPU workers, \(duration.rawValue).\n\n" + contribution
            alert.addButton(withTitle: "Start mining")
            alert.addButton(withTitle: "Cancel")
            guard alert.runModal() == .alertFirstButtonReturn else { return }
            guard !thermalUnsafe else { showError("Your Mac is too warm to start mining safely."); return }
        }
        thermalStop = false
        arguments += ["--output-dir", reportsDirectory.path]
        let logURL = reportsDirectory.appendingPathComponent(
            "app-\(job.command)-\(Int(Date().timeIntervalSince1970))-\(UUID().uuidString.prefix(8)).log")
        do {
            try FileManager.default.createDirectory(at: reportsDirectory, withIntermediateDirectories: true)
            guard FileManager.default.createFile(atPath: logURL.path, contents: nil,
                                                 attributes: [.posixPermissions: 0o600]) else {
                showError("Could not create the session log in the reports folder.")
                return
            }
            sessionLog = try FileHandle(forWritingTo: logURL)
            sessionLogFailed = false
        } catch {
            showError("Could not create the session log: \(error.localizedDescription)")
            return
        }

        let id = UUID()
        sessionID = id
        outputEnded = false
        exitInformation = nil
        pendingLine = ""
        hashes = 0
        acceptedShares = 0
        poolStats = "No share data yet"
        hashesPerSecond = nil
        workHeight = nil
        blockMessage = nil
        isStopping = false
        lastReport = logURL
        console = ""
        appendConsole("\(job.rawValue) · \(Date().formatted(date: .abbreviated, time: .standard))\n")
        if job == .check || job == .mine {
            nodeHeight = nil
            nodePeers = nil
            nodeSyncing = nil
        }

        let task = Process()
        let pipe = Pipe()
        task.executableURL = helper
        task.arguments = arguments             // Never interpolate arguments into a shell command.
        task.currentDirectoryURL = reportsDirectory
        var environment = ProcessInfo.processInfo.environment
        environment["PYTHONUNBUFFERED"] = "1"
        if poolMode { environment["NEONTIDE_POOL_PASSWORD"] = poolPassword }
        task.environment = environment
        task.standardInput = FileHandle.nullDevice
        task.standardOutput = pipe
        task.standardError = pipe
        task.terminationHandler = { [weak self] finished in
            let code = finished.terminationStatus
            let reason = finished.terminationReason
            DispatchQueue.main.async { self?.workerExited(id: id, code: code, reason: reason) }
        }
        process = task
        outputPipe = pipe
        activeJob = job
        isRunning = true
        statusTitle = job == .mine ? "Preparing to mine" : "\(job.rawValue) running"
        statusDetail = job == .mine
            ? (poolMode ? "Checking the pool and exact scanner before hashing." : "Checking the node, payout and exact scanner before hashing.")
            : job == .benchmark ? "Offline comparison of widths 1 and 4. Your node is not accessed."
            : job == .selftest ? "Offline correctness checks. Your node is not accessed."
            : (poolMode ? "Checking pool authorization and job delivery." : "Reading local node status and validating the block template.")
        do {
            try task.run()
            // The child owns its inherited descriptor. Closing the parent's copy
            // lets the reader receive EOF once every inherited writer has exited.
            try? pipe.fileHandleForWriting.close()
        } catch {
            task.terminationHandler = nil
            try? pipe.fileHandleForWriting.close()
            try? pipe.fileHandleForReading.close()
            process = nil
            outputPipe = nil
            activeJob = nil
            isRunning = false
            showError("Could not start the mining helper: \(error.localizedDescription)")
            try? sessionLog?.close()
            sessionLog = nil
            return
        }

        DispatchQueue.global(qos: .userInitiated).async { [weak self] in
            var decoder = UTF8StreamDecoder()
            var bytes = [UInt8](repeating: 0, count: 8192)
            let descriptor = pipe.fileHandleForReading.fileDescriptor
            while true {
                let count = bytes.withUnsafeMutableBytes { storage in
                    Darwin.read(descriptor, storage.baseAddress!, storage.count)
                }
                if count > 0 {
                    let text = decoder.decode(Data(bytes.prefix(count)))
                    if !text.isEmpty {
                        DispatchQueue.main.async { self?.receive(text, id: id) }
                    }
                } else if count == 0 {
                    break
                } else if errno != EINTR {
                    let message = "\n[Output stream: \(String(cString: strerror(errno)))]\n"
                    DispatchQueue.main.async { self?.receive(message, id: id) }
                    break
                }
            }
            let tail = decoder.decode(Data(), final: true)
            try? pipe.fileHandleForReading.close()
            DispatchQueue.main.async {
                if !tail.isEmpty { self?.receive(tail, id: id) }
                self?.streamEnded(id: id)
            }
        }
    }

    private var thermalUnsafe: Bool {
        let state = ProcessInfo.processInfo.thermalState
        return state == .serious || state == .critical
    }

    func enforceThermalSafety() {
        guard isRunning, !isStopping, (activeJob == .mine || activeJob == .benchmark), thermalUnsafe else { return }
        thermalStop = true
        stop()
        appendConsole("\n[Thermal protection: serious or critical pressure. No automatic restart.]\n")
        statusDetail = "Your Mac reports high thermal pressure. Stopping until you manually restart."
    }

    func stop() {
        guard isRunning, !isStopping else { return }
        isStopping = true
        statusTitle = "Stopping safely"
        statusDetail = "Waiting for current work and pending submissions to finish."
        appendConsole("\n[Stop requested. Waiting for the helper to finish current work.]\n")
        if let process = process, process.isRunning { process.interrupt() }
    }

    func shouldTerminate() -> NSApplication.TerminateReply {
        guard isRunning else { return .terminateNow }
        quitAfterStop = true
        stop()
        return .terminateLater
    }

    private func workerExited(id: UUID, code: Int32, reason: Process.TerminationReason) {
        guard id == sessionID else { return }
        exitInformation = (code, reason)
        finishIfDrained()
    }

    private func streamEnded(id: UUID) {
        guard id == sessionID else { return }
        if !pendingLine.isEmpty { parseLine(pendingLine); pendingLine = "" }
        outputEnded = true
        finishIfDrained()
    }

    private func finishIfDrained() {
        guard isRunning, outputEnded, let (code, reason) = exitInformation else { return }
        let stopped = isStopping && (code == 0 || code == 130 || (reason == .uncaughtSignal && code == SIGINT))
        let name = activeJob?.rawValue ?? "Task"
        appendConsole("\n[\(name) exited with status \(code).]\n")
        try? sessionLog?.close()
        sessionLog = nil
        process?.terminationHandler = nil
        process = nil
        outputPipe = nil
        isRunning = false
        isStopping = false
        activeJob = nil
        if stopped {
            statusTitle = thermalStop ? "Stopped for thermal protection" : "Stopped"
            statusDetail = thermalStop ? "Let your Mac cool. Mining will not restart automatically." : "The helper exited. Its session log is in the reports folder."
        } else if code == 0 {
            statusTitle = "\(name) complete"
            statusDetail = "Review the results below or open the reports folder."
        } else {
            statusTitle = "Needs attention"
            statusDetail = "The helper exited with status \(code). Read the last error in the log."
            if errorMessage == nil { errorMessage = "The task did not finish successfully. Its log and report contain the details." }
        }
        if quitAfterStop {
            quitAfterStop = false
            NSApplication.shared.reply(toApplicationShouldTerminate: true)
        }
    }

    private func receive(_ text: String, id: UUID) {
        guard id == sessionID else { return }
        appendConsole(text)
        pendingLine += text
        while let end = pendingLine.firstIndex(of: "\n") {
            let line = String(pendingLine[..<end])
            pendingLine.removeSubrange(...end)
            parseLine(line)
        }
        if pendingLine.count > 32_768 { pendingLine = String(pendingLine.suffix(32_768)) }
    }

    private func parseLine(_ raw: String) {
        let line = raw.trimmingCharacters(in: .whitespacesAndNewlines)
        if line.hasPrefix("POOL_STATS ") {
            let fields = line.split(separator: " ")
            if fields.count == 7 {
                hashes = UInt64(fields[1]) ?? hashes
                hashesPerSecond = Double(fields[3])
                acceptedShares = UInt64(fields[4]) ?? acceptedShares
                poolStats = "User accepted \(fields[4]) · rejected \(fields[5]) · best diff \(fields[6]) · developer reserved hashes \(fields[2])"
                if !isStopping { statusTitle = "Mining on pool"; statusDetail = poolStats }
            }
        }
        if line.hasPrefix("DEV_STATS ") { poolStats = line }
        if let values = captures("([0-9,]+) hashes checked \\| ([0-9,]+) hashes/s .*height ([0-9]+)", in: line) {
            hashes = UInt64(values[0].replacingOccurrences(of: ",", with: "")) ?? hashes
            hashesPerSecond = Double(values[1].replacingOccurrences(of: ",", with: ""))
            workHeight = Int(values[2])
            if !isStopping {
                statusTitle = "Mining on your node"
                statusDetail = "\(workers) workers · \(lanes) nonce lanes each · mainnet"
            }
        }
        if let values = captures("(?:Bounded run completed|Stopped): ([0-9,]+) hashes in ([0-9.]+)s", in: line),
           let count = UInt64(values[0].replacingOccurrences(of: ",", with: "")),
           let seconds = Double(values[1]), seconds > 0 {
            hashes = count
            hashesPerSecond = Double(count) / seconds
        }
        if let values = captures("^Height ([0-9]+): proposal passed", in: line) { workHeight = Int(values[0]) }
        if let values = captures("\"blocks\"\\s*:\\s*([0-9]+)", in: line) { nodeHeight = Int(values[0]) }
        if let values = captures("\"connections\"\\s*:\\s*([0-9]+)", in: line) { nodePeers = Int(values[0]) }
        if line.contains("\"initialblockdownload\": false") { nodeSyncing = false }
        if line.contains("\"initialblockdownload\": true") { nodeSyncing = true }
        if line.hasPrefix("Backend: ") { backend = String(line.dropFirst("Backend: ".count)) }
        if line.hasPrefix("Report: ") {
            let url = URL(fileURLWithPath: String(line.dropFirst("Report: ".count))).standardizedFileURL
            if url.path.hasPrefix(reportsDirectory.standardizedFileURL.path + "/") { lastReport = url }
        }
        if line.hasPrefix("FOUND verified full-target candidate") {
            blockMessage = "A full-target candidate was found and saved. Awaiting the node's submission result."
        }
        if line.hasPrefix("User: full network-target candidate") {
            blockMessage = "Your pool work found a full-target candidate. This is not yet a confirmed Bitcoin block."
        }
        if line.hasPrefix("Developer: full network-target candidate") {
            blockMessage = "Developer contribution work found a full-target candidate. Its rewards belong to the developer; chain confirmation is not established."
        }
        if line.hasPrefix("Core reports the block on its active chain") { blockMessage = line }
        if line.contains("Core did not accept this candidate") || line.contains("not on the active chain") {
            blockMessage = line
        }
        if line.hasPrefix("STOP:") || line.hasPrefix("ERROR:") { errorMessage = line }
    }

    private func captures(_ pattern: String, in text: String) -> [String]? {
        guard let regex = try? NSRegularExpression(pattern: pattern),
              let match = regex.firstMatch(in: text, range: NSRange(text.startIndex..., in: text)) else { return nil }
        return (1..<match.numberOfRanges).compactMap { index in
            Range(match.range(at: index), in: text).map { String(text[$0]) }
        }
    }

    private func appendConsole(_ text: String) {
        console += text
        if let log = sessionLog, !sessionLogFailed {
            do { try log.write(contentsOf: Data(text.utf8)) }
            catch {
                sessionLogFailed = true
                errorMessage = "The session log could not be written: \(error.localizedDescription). Current work continues."
                console += "\n[Session log write failed; inspect the reports folder.]\n"
            }
        }
        if console.count > consoleLimit { console = String(console.suffix(consoleLimit)) }
        consoleRevision += 1
    }

    private func expanded(_ path: String) -> String { (path as NSString).expandingTildeInPath }

    private func showError(_ message: String) {
        errorMessage = message
        statusTitle = "Needs attention"
        statusDetail = message
        appendConsole("\n[\(message)]\n")
    }
}

@MainActor
private final class MinerAppDelegate: NSObject, NSApplicationDelegate {
    weak var controller: MinerController?
    func applicationShouldTerminate(_ sender: NSApplication) -> NSApplication.TerminateReply {
        controller?.shouldTerminate() ?? .terminateNow
    }
    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }
}

@MainActor
private struct MinerView: View {
    @ObservedObject var model: MinerController

    var body: some View {
        VStack(spacing: 0) {
        ScrollView {
            VStack(alignment: .leading, spacing: 20) {
                header
                HStack(spacing: 12) {
                    StatTile(title: "SESSION HASHRATE", value: model.rateDescription, unit: "MH/s")
                    StatTile(title: "HASHES CHECKED", value: model.hashes.formatted(), unit: "candidates")
                    if model.connectionMode == "node" {
                        StatTile(title: "WORK HEIGHT", value: model.workHeight?.formatted() ?? "—", unit: "mainnet")
                    } else {
                        StatTile(title: "ACCEPTED SHARES", value: model.acceptedShares.formatted(), unit: "reported by your pool")
                    }
                }
                status
                settings
                DisclosureGroup("Activity log & diagnostics", isExpanded: $model.showLogs) { logs }
                Text("Mining uses electricity. CPU mining is unlikely to earn meaningful rewards. Never enter a wallet seed phrase or private key.")
                    .font(.caption).foregroundStyle(.secondary)
            }
            .padding(24)
        }
        Divider()
        controls.padding(16)
        }
        .background(Color(nsColor: .windowBackgroundColor))
        .frame(minWidth: 900, minHeight: 740)
        .tint(.teal)
        .onReceive(NotificationCenter.default.publisher(for: ProcessInfo.thermalStateDidChangeNotification).receive(on: DispatchQueue.main)) { _ in
            model.enforceThermalSafety()
        }
        .onReceive(Timer.publish(every: 5, on: .main, in: .common).autoconnect()) { _ in
            model.enforceThermalSafety()
        }
    }

    private var header: some View {
        HStack(alignment: .center, spacing: 14) {
            Image(systemName: "waveform.path")
                .font(.system(size: 30, weight: .medium))
                .foregroundStyle(.teal)
                .frame(width: 58, height: 58)
                .background(.teal.opacity(0.10), in: RoundedRectangle(cornerRadius: 16))
            VStack(alignment: .leading, spacing: 4) {
                Text("NeonTide Miner").font(.system(size: 27, weight: .semibold))
                Text("Start with the Mac you already own.").font(.subheadline).foregroundStyle(.secondary)
            }
            Spacer()
            Text("V1 BETA")
                .font(.system(size: 10, weight: .semibold, design: .rounded))
                .tracking(1.3).padding(.horizontal, 11).padding(.vertical, 7)
                .background(Color.secondary.opacity(0.10), in: Capsule())
        }
    }

    private var destination: String {
        if model.connectionMode == "node" { return "node" }
        if model.connectionMode == "custom" { return "custom" }
        switch model.poolURL {
        case publicSoloURL: return "solo"
        case publicPPLNSURL: return "pplns"
        case braiinsURL: return "braiins"
        default: return "custom"
        }
    }

    private func selectDestination(_ value: String) {
        let old = destination
        guard old != value else { return }
        if value == "node" { model.connectionMode = "node"; return }
        // Don't accidentally reuse a pool account or password with a different operator.
        let bothPublic = ["solo", "pplns"].contains(old) && ["solo", "pplns"].contains(value)
        if !bothPublic { model.poolUser = ""; model.poolPassword = "x" }
        model.connectionMode = value == "custom" ? "custom" : "pool"
        switch value {
        case "solo": model.poolURL = publicSoloURL
        case "pplns": model.poolURL = publicPPLNSURL
        case "braiins": model.poolURL = braiinsURL
        default: model.poolURL = ""
        }
    }

    private var settings: some View {
        VStack(alignment: .leading, spacing: 15) {
            Label("1. Choose how to mine", systemImage: "network").font(.headline)
            Picker("Mining destination", selection: Binding(get: { destination }, set: { selectDestination($0) })) {
                Text("Public Pool · Solo (try mining)").tag("solo")
                Text("Public Pool · PPLNS (shared rewards)").tag("pplns")
                Text("Braiins Pool · Advanced").tag("braiins")
                Text("Custom Stratum V1 · Advanced").tag("custom")
                Text("My Bitcoin Core node · Advanced").tag("node")
            }
            if destination == "solo" || destination == "pplns" {
                Text(destination == "solo" ? "Solo: a reward requires finding a valid Bitcoin block. The odds on a Mac are extremely small." : "Shared rewards: payouts depend on accepted shares, pool blocks and payout rules. CPU shares may be very infrequent.")
                    .font(.caption).foregroundStyle(.secondary)
                Label("2. Your Bitcoin receiving address", systemImage: "wallet.pass").font(.headline)
                TextField("Paste your public BTC address (bc1…)", text: $model.poolUser)
                    .font(.system(.body, design: .monospaced))
                Text("No Bitcoin Core download or pool account needed for these presets, subject to pool compatibility. Worker suffix is optional. Never enter wallet secrets.")
                    .font(.caption).foregroundStyle(.secondary)
            } else if destination != "node" {
                if destination != "braiins" { TextField("stratum+tls://host:port", text: $model.poolURL) }
                TextField("BTC address.worker or pool username.worker", text: $model.poolUser)
                SecureField("Pool worker password", text: $model.poolPassword)
                Text("Stratum V1. Pool compatibility is experimental. TLS is preferred; plaintext TCP is for trusted local servers. Never enter wallet secrets.")
                    .font(.caption).foregroundStyle(.secondary)
            } else {
                VStack(alignment: .leading, spacing: 6) {
                    Text("Bitcoin Core data folder").font(.subheadline.weight(.medium))
                    HStack {
                        TextField("Choose your Core data folder", text: $model.nodeDirectory)
                        Button("Choose…") { model.chooseNodeDirectory() }
                    }
                    Text(model.nodeSummary).font(.caption).foregroundStyle(.secondary)
                }
                TextField("Your public mainnet Bitcoin receiving address", text: $model.payoutAddress)
                    .font(.system(.body, design: .monospaced))
            }
            if destination != "node" { Text(model.poolStats).font(.caption).textSelection(.enabled) }
            VStack(alignment: .leading, spacing: 8) {
                Toggle("Support development with up to 1% of hashing work", isOn: $model.developerFeeEnabled)
                    .toggleStyle(.checkbox)
                    .font(.subheadline.weight(.medium))
                if model.developerFeeEnabled {
                    Text("Enabled: at least 99% of counted work stays with your pool or node; up to 1% goes separately to Public Pool PPLNS.")
                        .font(.caption)
                    Text("Developer work earns its own rewards. No work is diverted during checks or benchmarks, or when the developer pool is unavailable.")
                        .font(.caption).foregroundStyle(.secondary)
                } else {
                    Text("Off: all hashing work goes to your chosen pool or node.")
                        .font(.caption).foregroundStyle(.secondary)
                }
                Text("Developer receiving address")
                    .font(.caption2).foregroundStyle(.secondary)
                Text(developerRewardAddress)
                    .font(.system(size: 11, design: .monospaced))
                    .textSelection(.enabled)
                    .fixedSize(horizontal: false, vertical: true)
            }
            .padding(12)
            .frame(maxWidth: .infinity, alignment: .leading)
            .background(Color.teal.opacity(0.05), in: RoundedRectangle(cornerRadius: 10))
            Label("3. Choose how much CPU to use", systemImage: "cpu").font(.headline)
            cpuAllocation
            HStack(alignment: .top, spacing: 24) {
                VStack(alignment: .leading, spacing: 8) {
                    Text("Mining duration").font(.subheadline.weight(.medium))
                    Picker("Mining duration", selection: $model.duration) {
                        ForEach(MiningDuration.allCases) { value in Text(value.rawValue).tag(value) }
                    }.labelsHidden().frame(width: 180)
                }
                Spacer(minLength: 0)
            }
            DisclosureGroup("Advanced settings & tests", isExpanded: $model.advanced) {
                VStack(alignment: .leading, spacing: 10) {
                VStack(alignment: .leading, spacing: 8) {
                    Text("Nonce lanes per worker").font(.subheadline.weight(.medium))
                    Picker("Nonce lanes", selection: $model.lanes) {
                        Text("1 · baseline").tag(1)
                        Text("4 · interleaved").tag(4)
                    }.pickerStyle(.segmented).labelsHidden().frame(width: 230)
                }
                    if destination == "solo" || destination == "pplns" {
                        Text(model.poolURL).font(.caption).textSelection(.enabled)
                        SecureField("Pool worker password (usually x)", text: $model.poolPassword)
                    }
                    HStack {
                        Button("Check connection") { model.start(.check) }
                        Button("Self-test") { model.start(.selftest) }
                        Button("Benchmark") { model.start(.benchmark) }
                    }
                    if destination == "node" {
                    HStack {
                        Text("Local RPC port")
                        TextField("8332", text: $model.rpcPort).frame(width: 85)
                        Text("127.0.0.1 only").foregroundStyle(.secondary)
                    }
                    HStack {
                        TextField("Cookie file · leave blank to use .cookie in the data folder", text: $model.cookiePath)
                        Button("Choose…") { model.chooseCookie() }
                        Button("Reset") { model.cookiePath = "" }.disabled(model.cookiePath.isEmpty)
                    }
                    }
                }.padding(.top, 10)
            }
            .font(.subheadline)
        }
        .textFieldStyle(.roundedBorder)
        .padding(18)
        .background(Color(nsColor: .controlBackgroundColor), in: RoundedRectangle(cornerRadius: 14))
        .disabled(model.isRunning)
    }

    private var cpuAllocation: some View {
        VStack(alignment: .leading, spacing: 9) {
            HStack {
                Label("CPU cores / mining workers", systemImage: "cpu")
                    .font(.subheadline.weight(.semibold))
                Spacer()
                Text("\(model.workers) / \(model.maximumWorkers)")
                    .font(.system(.title3, design: .monospaced).weight(.semibold))
                    .monospacedDigit()
            }
            if model.maximumWorkers > 1 {
                HStack {
                    Text("1").font(.caption).foregroundStyle(.secondary)
                    Slider(value: Binding<Double>(
                        get: { Double(model.workers) },
                        set: { model.workers = CPUAllocation.clamp(Int($0.rounded()), maximum: model.maximumWorkers) }
                    ), in: 1...Double(model.maximumWorkers), step: 1)
                    .accessibilityLabel("Mining CPU worker count")
                    .accessibilityValue("\(model.workers) of \(model.maximumWorkers)")
                    Text("\(model.maximumWorkers)").font(.caption).foregroundStyle(.secondary)
                }
            }
            HStack(spacing: 8) {
                Button("Light · \(CPUAllocation.light(model.maximumWorkers))") {
                    model.workers = CPUAllocation.light(model.maximumWorkers)
                }
                Button("Balanced · \(CPUAllocation.balanced(model.maximumWorkers))") {
                    model.workers = CPUAllocation.balanced(model.maximumWorkers)
                }
                Button("Maximum · \(model.maximumWorkers)") {
                    model.workers = model.maximumWorkers
                }
                Spacer(minLength: 4)
                Stepper("Workers", value: $model.workers, in: 1...model.maximumWorkers)
                    .labelsHidden()
                    .accessibilityLabel("Adjust worker count by one")
            }
            Text("\(model.workers) mining threads requested. macOS schedules them across performance and efficiency cores; no cores are reserved or pinned. This setting applies to mining and benchmarks. Stop the current task to change it.")
                .font(.caption).foregroundStyle(.secondary)
                .fixedSize(horizontal: false, vertical: true)
        }
        .padding(12)
        .background(Color.secondary.opacity(0.06), in: RoundedRectangle(cornerRadius: 10))
    }

    private var controls: some View {
        HStack(spacing: 10) {
            Text("No mining starts until you approve.").font(.caption).foregroundStyle(.secondary)
            Spacer(minLength: 8)
            if model.isRunning {
                Button { model.stop() } label: { Label(model.isStopping ? "Stopping…" : "Stop", systemImage: "stop.fill") }
                    .disabled(model.isStopping).keyboardShortcut(".", modifiers: .command)
            }
            Button { model.start(.mine) } label: { Label("Start mining", systemImage: "play.fill") }
                .buttonStyle(.borderedProminent)
                .disabled(model.isRunning || (model.connectionMode == "node" ? model.trimmedAddress.isEmpty : model.poolUser.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty))
        }
        .buttonStyle(.bordered)
        .controlSize(.large)
    }

    private var status: some View {
        VStack(alignment: .leading, spacing: 9) {
            HStack(alignment: .top, spacing: 12) {
                if model.isRunning {
                    ProgressView().controlSize(.small).padding(.top, 2)
                } else {
                    Image(systemName: model.errorMessage == nil ? "circle.fill" : "exclamationmark.circle.fill")
                        .foregroundStyle(model.errorMessage == nil ? Color.teal : Color.orange).padding(.top, 3)
                }
                VStack(alignment: .leading, spacing: 4) {
                    Text(model.statusTitle).font(.headline)
                    Text(model.statusDetail).font(.subheadline).foregroundStyle(.secondary)
                }
                Spacer()
            }
            if let message = model.blockMessage {
                Label(message, systemImage: "doc.badge.clock").font(.subheadline).textSelection(.enabled)
            }
            if let error = model.errorMessage {
                Text(error).font(.caption).foregroundStyle(.orange).textSelection(.enabled)
            }
        }
        .padding(16)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(Color.teal.opacity(0.06), in: RoundedRectangle(cornerRadius: 12))
    }

    private var logs: some View {
        VStack(alignment: .leading, spacing: 10) {
            HStack {
                Label("Activity", systemImage: "terminal").font(.headline)
                Spacer()
                Toggle("Follow log", isOn: $model.followLog).toggleStyle(.checkbox).font(.caption)
                Button("Clear") { model.clearConsole() }.font(.caption)
                Button("Reports") { model.openReports() }.font(.caption)
                if model.lastReport != nil {
                    Button("Latest report") { model.revealReport() }.font(.caption)
                }
            }
            ScrollViewReader { reader in
                ScrollView([.vertical, .horizontal]) {
                    VStack(alignment: .leading, spacing: 0) {
                        Text(model.console)
                            .font(.system(size: 11.5, design: .monospaced))
                            .textSelection(.enabled)
                            .frame(maxWidth: .infinity, alignment: .leading)
                        Color.clear.frame(height: 1).id("console-end")
                    }.padding(14)
                }
                .frame(height: 235)
                .background(Color(nsColor: .textBackgroundColor), in: RoundedRectangle(cornerRadius: 10))
                .onChange(of: model.consoleRevision) { _ in
                    if model.followLog { reader.scrollTo("console-end", anchor: .bottom) }
                }
            }
            Text("Recent output is kept here. Detailed reports are saved locally in Application Support / NeonTideMiner / runs.")
                .font(.caption2).foregroundStyle(.secondary)
        }
    }
}

private struct StatTile: View {
    let title: String
    let value: String
    let unit: String
    var body: some View {
        VStack(alignment: .leading, spacing: 7) {
            Text(title).font(.system(size: 10, weight: .semibold)).tracking(1).foregroundStyle(.secondary)
            Text(value).font(.system(size: 25, weight: .medium, design: .rounded)).monospacedDigit().lineLimit(1).minimumScaleFactor(0.6)
            Text(unit).font(.caption).foregroundStyle(.secondary)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(16)
        .background(Color(nsColor: .controlBackgroundColor), in: RoundedRectangle(cornerRadius: 13))
    }
}

@main
@MainActor
struct NeonTideMinerApp: App {
    @NSApplicationDelegateAdaptor(MinerAppDelegate.self) private var appDelegate
    @StateObject private var controller = MinerController()

    var body: some Scene {
        Window("NeonTide Miner", id: "main") {
            MinerView(model: controller)
                .onAppear { appDelegate.controller = controller }
        }
        .defaultSize(width: 1000, height: 960)
        .commands {
            CommandGroup(replacing: .appInfo) {
                Button("About NeonTide Miner") {
                    NSApplication.shared.orderFrontStandardAboutPanel(options: [
                        .applicationName: "NeonTide Miner",
                        .applicationVersion: Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String ?? "Preview",
                        .credits: NSAttributedString(string: "An experimental Apple Silicon Bitcoin miner. Choose a compatible Stratum V1 pool or your own Bitcoin Core node. Native V2 is not included.\n\nMining consumes electricity; rewards are not guaranteed. Optional developer work (up to 1%) is on by default, disclosed and explicitly approved before mining. No seed phrase or private key is needed.")
                    ])
                }
            }
        }
    }
}
