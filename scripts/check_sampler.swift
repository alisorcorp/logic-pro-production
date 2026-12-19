#!/usr/bin/env swift
import AVFoundation
import Foundation

// Offline playback test for the output of build_instruments.py on macOS.
// Each trigger gets its own clean engine. No Logic project or audio output is used.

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
    guard file.hasPrefix("Samples/PM ") || file.hasPrefix("Samples/NY "),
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

// Correlate both channels without changing alignment. The sampler applies velocity gain.
func play(_ zone: Zone, _ velocity: UInt8) throws -> Double {
  let source = try AVAudioFile(forReading: zone.wav)
  let format = source.processingFormat
  guard format.sampleRate == 48000, format.channelCount == 2, source.length > 0,
    let dry = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: 4096),
    let wet = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: 4096)
  else { throw CheckError("Expected 48 kHz stereo audio") }
  let engine = AVAudioEngine()
  let sampler = AVAudioUnitSampler()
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
  try sampler.loadInstrument(at: zone.instrument)
  engine.prepare()
  try engine.start()
  defer { engine.stop() }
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
  let match = xy / sqrt(xx * yy)
  guard match.isFinite else { throw CheckError("Silent or invalid audio") }
  return match
}

func check(_ folder: String, edges: Bool) throws -> Int32 {
  let root = URL(fileURLWithPath: folder, isDirectory: true).standardizedFileURL
    .resolvingSymlinksInPath()
  let table = root.appendingPathComponent("Sampler Zones.csv")
  let lines = try String(contentsOf: table, encoding: .utf8).split(whereSeparator: { $0.isNewline })
  let header = "Name,Root note,First note,Last note,Low velocity,High velocity,File"
  guard lines.count > 1, lines[0] == header || lines[0] == header + ",Level (dB)" else {
    throw CheckError("Use the unedited table from build_instruments.py")
  }
  let columns = lines[0].split(separator: ",").count
  let zones = try lines.dropFirst().map { try Zone(String($0), root: root, columns: columns) }
  var checked = 0
  var failed = 0
  var lowest = 1.0
  for zone in zones {
    let middle = (zone.low + zone.high) / 2
    let velocities = edges ? Set([zone.low, middle, zone.high]).sorted() : [middle]
    for velocity in velocities {
      let id = "\(zone.name), key \(zone.note), velocity \(velocity), \(zone.wav.lastPathComponent)"
      do {
        let score = try autoreleasepool { try play(zone, velocity) }
        lowest = min(lowest, score)
        if score < 0.98 {
          print("Check \(id) — correlation \(score)")
          failed += 1
        }
      } catch {
        throw CheckError("\(id) — \(error)")
      }
      checked += 1
    }
  }
  let count = Set(zones.map { $0.name }).count
  print(
    "\(count) instruments, \(zones.count) zones, \(checked - failed)/\(checked) triggers matched.")
  print(String(format: "Lowest stereo waveform correlation %.6f", lowest))
  return failed == 0 ? 0 : 1
}

let args = Array(CommandLine.arguments.dropFirst())
let usage = "Usage: xcrun swift -O scripts/check_sampler.swift BANK_FOLDER [--edges]"
if args == ["--help"] {
  print(usage)
  exit(0)
}
do {
  guard args.count == 1 || (args.count == 2 && args.last == "--edges") else {
    throw CheckError(usage)
  }
  exit(try check(args[0], edges: args.count == 2))
} catch {
  FileHandle.standardError.write(Data("Sampler check failed: \(error)\n".utf8))
  exit(2)
}
