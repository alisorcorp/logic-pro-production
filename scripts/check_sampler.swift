#!/usr/bin/env swift
import AVFoundation
import Foundation

// Offline playback test for the output of build_instruments.py on macOS.
// Run each instrument in its own process without opening Logic or using an audio output.

struct CheckError: Error, CustomStringConvertible {
  let description: String
  init(_ message: String) { description = message }
}

struct Zone {
  let name: String
  let note: UInt8
  let low: UInt8
  let high: UInt8
  let wav: URL
  let instrument: URL

  init(_ row: String, root: URL, columns: Int) throws {
    // These generated tables have no quoted fields or embedded commas.
    let cells = row.components(separatedBy: ",")
    guard cells.count == columns, !row.contains("\""), !cells[0].isEmpty,
      !cells[0].contains("/"), let key = UInt8(cells[1]),
      let first = UInt8(cells[2]), let last = UInt8(cells[3]),
      first <= key, key <= last, last <= 127,
      let lo = UInt8(cells[4]), let hi = UInt8(cells[5]),
      lo >= 1, lo <= hi, hi <= 127
    else { throw CheckError("Invalid generated zone: \(row)") }
    name = cells[0]
    note = key
    low = lo
    high = hi
    let file = cells[6]
    guard
      file.hasPrefix("Samples/PM ") || file.hasPrefix("Samples/NY ")
        || file.hasPrefix("Samples/VD "),
      file.hasSuffix(".wav"), file.split(separator: "/").count == 2
    else { throw CheckError("Unexpected generated filename: \(file)") }
    let prefix = file.dropFirst("Samples/".count).prefix(3)
    wav = root.appendingPathComponent(file).resolvingSymlinksInPath()
    instrument = root.appendingPathComponent("\(prefix)\(name).exs").resolvingSymlinksInPath()
    for url in [wav, instrument] {
      guard url.path.hasPrefix(root.path + "/"),
        FileManager.default.isReadableFile(atPath: url.path)
      else {
        throw CheckError("Missing or external file: \(url.path)")
      }
    }
  }
}

// Loading an instrument for every single note can exhaust resources in long
// runs. Keep its full map loaded and check for a clean start on each trigger.
final class OfflineSampler {
  let engine = AVAudioEngine()
  let sampler = AVAudioUnitSampler()

  init(_ url: URL) throws {
    guard let format = AVAudioFormat(standardFormatWithSampleRate: 48000, channels: 2)
    else { throw CheckError("Missing stereo format") }
    engine.attach(sampler)
    #if compiler(>=6.4)
      if #available(macOS 27, *) {
        try engine.connectNode(sampler, to: engine.mainMixerNode, format: format)
      } else {
        engine.connect(sampler, to: engine.mainMixerNode, format: format)
      }
    #else
      engine.connect(sampler, to: engine.mainMixerNode, format: format)
    #endif
    try engine.enableManualRenderingMode(.offline, format: format, maximumFrameCount: 4096)
    try sampler.loadInstrument(at: url)
    engine.prepare()
    try engine.start()
  }

  deinit {
    engine.stop()
    engine.detach(sampler)
  }

  // Correlate both channels without changing alignment. The sampler applies velocity gain.
  func play(_ zone: Zone, _ velocity: UInt8) throws -> Double {
    let source = try AVAudioFile(forReading: zone.wav)
    let format = source.processingFormat
    guard format.sampleRate == 48000, format.channelCount == 2, source.length > 0,
      let dry = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: 4096),
      let wet = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: 4096)
    else { throw CheckError("Expected 48 kHz stereo audio") }
    #if compiler(>=6.4)
      if #available(macOS 27, *) {
        sampler.withAUAudioUnit { $0.reset() }
      } else {
        sampler.auAudioUnit.reset()
      }
    #else
      sampler.auAudioUnit.reset()
    #endif
    guard try engine.renderOffline(1024, to: wet) == .success,
      wet.frameLength == 1024, let head = wet.floatChannelData
    else { throw CheckError("Incomplete sampler preroll") }
    for channel in 0..<2 {
      if UnsafeBufferPointer(start: head[channel], count: 1024).contains(where: {
        abs($0) > 0.0000001
      }) {
        throw CheckError("Previous note still sounding after reset")
      }
    }
    sampler.startNote(zone.note, withVelocity: velocity, onChannel: 0)
    var left = AVAudioFrameCount(min(source.length, 3 * 48000))
    var xx = 0.0
    var yy = 0.0
    var xy = 0.0
    while left > 0 {
      let count = min(4096, left)
      try source.read(into: dry, frameCount: count)
      guard try engine.renderOffline(count, to: wet) == .success,
        dry.frameLength == count, wet.frameLength == count,
        let recorded = dry.floatChannelData, let rendered = wet.floatChannelData
      else { throw CheckError("Incomplete offline render") }
      for channel in 0..<2 {
        let a = recorded[channel]
        let b = rendered[channel]
        for i in 0..<Int(count) {
          let x = Double(a[i])
          let y = Double(b[i])
          xx += x * x
          yy += y * y
          xy += x * y
        }
      }
      left -= count
    }
    sampler.stopNote(zone.note, onChannel: 0)
    let match = xy / sqrt(xx * yy)
    guard match.isFinite else { throw CheckError("Silent or invalid audio") }
    return match
  }
}

struct Result: Codable {
  var checked = 0
  var lowest = 1.0
  var differences: [String] = []
}

func check(_ zones: [Zone], edges: Bool) throws -> Result {
  guard let file = zones.first?.instrument, zones.allSatisfy({ $0.instrument == file })
  else { throw CheckError("Expected one instrument") }
  let player = try OfflineSampler(file)
  var result = Result()
  for zone in zones {
    let middle = (zone.low + zone.high) / 2
    let velocities = edges ? Set([zone.low, middle, zone.high]).sorted() : [middle]
    for velocity in velocities {
      let id = "\(zone.name), key \(zone.note), velocity \(velocity), \(zone.wav.lastPathComponent)"
      do {
        let score = try autoreleasepool { try player.play(zone, velocity) }
        result.lowest = min(result.lowest, score)
        if score < 0.98 { result.differences.append("Check \(id) — correlation \(score)") }
      } catch {
        throw CheckError("\(id) — \(error)")
      }
      result.checked += 1
    }
  }
  return result
}

// On long runs a previously loaded EXS can change which keys respond even
// with a new engine. Load each bank cold, without retrying failed triggers.
func isolated(_ root: URL, name: String, edges: Bool) throws -> Result {
  let process = Process()
  let output = Pipe()
  let program = URL(fileURLWithPath: CommandLine.arguments[0]).standardizedFileURL
  let args = [root.path] + (edges ? ["--edges"] : []) + ["--worker", name]
  if program.pathExtension == "swift" {
    process.executableURL = URL(fileURLWithPath: "/usr/bin/xcrun")
    process.arguments = ["swift", "-O", program.path] + args
  } else {
    process.executableURL = program
    process.arguments = args
  }
  process.standardOutput = output
  try process.run()
  let data = output.fileHandleForReading.readDataToEndOfFile()
  process.waitUntilExit()
  guard process.terminationStatus == 0 else { throw CheckError("Could not test \(name)") }
  return try JSONDecoder().decode(Result.self, from: data)
}

func run(_ folder: String, edges: Bool, worker: String?) throws -> Int32 {
  let root = URL(fileURLWithPath: folder, isDirectory: true).standardizedFileURL
    .resolvingSymlinksInPath()
  let table = root.appendingPathComponent("Sampler Zones.csv")
  let lines = try String(contentsOf: table, encoding: .utf8).split(whereSeparator: { $0.isNewline })
  let header = "Name,Root note,First note,Last note,Low velocity,High velocity,File"
  guard lines.count > 1, lines[0] == header || lines[0] == header + ",Level (dB)" else {
    throw CheckError("Use the unedited table from build_instruments.py")
  }
  let columns = lines[0].split(separator: ",").count
  let rows = lines.dropFirst().filter { line in
    guard let selected = worker else { return true }
    return line.hasPrefix(selected + ",")
  }
  let zones = try rows.map { try Zone(String($0), root: root, columns: columns) }
  if worker != nil {
    let result = try check(zones, edges: edges)
    FileHandle.standardOutput.write(try JSONEncoder().encode(result))
    return 0
  }
  let names = Set(zones.map { $0.name }).sorted()
  var checked = 0
  var failed = 0
  var lowest = 1.0
  for name in names {
    let result =
      try names.count == 1 ? check(zones, edges: edges) : isolated(root, name: name, edges: edges)
    for detail in result.differences { print(detail) }
    checked += result.checked
    failed += result.differences.count
    lowest = min(lowest, result.lowest)
  }
  print(
    "\(names.count) instruments, \(zones.count) zones, \(checked - failed)/\(checked) triggers matched."
  )
  print(String(format: "Lowest stereo waveform correlation %.6f", lowest))
  return failed == 0 ? 0 : 1
}

var args = Array(CommandLine.arguments.dropFirst())
let usage = "Usage: xcrun swift -O scripts/check_sampler.swift BANK_FOLDER [--edges]"
if args == ["--help"] {
  print(usage)
  exit(0)
}
do {
  var worker: String?
  if args.count >= 3, args[args.count - 2] == "--worker" {
    worker = args.removeLast()
    args.removeLast()
  }
  guard args.count == 1 || (args.count == 2 && args.last == "--edges") else {
    throw CheckError(usage)
  }
  exit(try run(args[0], edges: args.count == 2, worker: worker))
} catch {
  FileHandle.standardError.write(Data("Sampler check failed: \(error)\n".utf8))
  exit(2)
}
