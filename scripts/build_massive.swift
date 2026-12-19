#!/usr/bin/env swift
// Recreate two edits with the user's local Massive X AU and Agonic Drone base.
// Render into memory only. Do not launch Logic or change the system audio output.

import AVFoundation
import AppKit
import Foundation

struct BuildError: Error, CustomStringConvertible {
  let description: String
  init(_ text: String) { description = text }
}

let usage = "Usage: xcrun swift scripts/build_massive.swift AGONIC_DRONE.aupreset NEW_FOLDER"
let component = AudioComponentDescription(
  componentType: kAudioUnitType_MusicDevice,
  componentSubType: 0x4e69_2448, componentManufacturer: 0x2d4e_492d,
  componentFlags: 0, componentFlagsMask: 0)

struct Control {
  let id: AudioUnitParameterID
  let label: String
  let values: [Float]
}

func loadControls() throws -> [Control] {
  let location = URL(fileURLWithPath: #filePath).deletingLastPathComponent()
    .deletingLastPathComponent().appendingPathComponent("assets/audio-units/massive-x.tsv")
  let lines = try String(contentsOf: location, encoding: .utf8).split(whereSeparator: {
    $0.isNewline
  })
  var controls: [Control] = []
  for line in lines.dropFirst() {
    let row = line.split(separator: "\t", omittingEmptySubsequences: false)
    guard row.count == 6, let id = AudioUnitParameterID(row[0]), let a = Float(row[2]),
      let b = Float(row[3]), (0...1).contains(a), (0...1).contains(b)
    else { throw BuildError("Invalid Massive X control row: \(line)") }
    controls.append(Control(id: id, label: String(row[1]), values: [a, b]))
  }
  guard controls.count == 26, Set(controls.map { $0.id }).count == controls.count
  else { throw BuildError("Incomplete or duplicate Massive X controls") }
  return controls
}

func readPreset(_ url: URL) throws -> [String: Any] {
  let data = try Data(contentsOf: url)
  guard
    let state = try PropertyListSerialization.propertyList(from: data, format: nil)
      as? [String: Any],
    state["type"] as? UInt32 == component.componentType,
    state["subtype"] as? UInt32 == component.componentSubType,
    state["manufacturer"] as? UInt32 == component.componentManufacturer,
    let content = state["vstdata"] as? Data, !content.isEmpty
  else { throw BuildError("Expected a Massive X Audio Unit preset saved from Agonic Drone") }
  return state
}

// The AU can defer state changes to its render thread. Process silent blocks,
// then audition a key and check controls again in a fresh instance on reload.
func render(
  _ state: [String: Any], controls: [Control], index: Int, apply: Bool
) throws -> [String: Any] {
  let engine = AVAudioEngine()
  let synth = AVAudioUnitMIDIInstrument(audioComponentDescription: component)
  guard let format = AVAudioFormat(standardFormatWithSampleRate: 48000, channels: 2),
    let block = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: 256)
  else { throw BuildError("Cannot create stereo render buffer") }
  engine.attach(synth)
  #if compiler(>=6.4)
    if #available(macOS 27, *) {
      try engine.connectNode(synth, to: engine.mainMixerNode, format: format)
    } else {
      engine.connect(synth, to: engine.mainMixerNode, format: format)
    }
  #else
    engine.connect(synth, to: engine.mainMixerNode, format: format)
  #endif
  try engine.enableManualRenderingMode(.offline, format: format, maximumFrameCount: 256)
  engine.prepare()
  try engine.start()
  defer { engine.stop() }
  func run(_ blocks: Int) throws -> Float {
    var peak: Float = 0
    for _ in 0..<blocks {
      guard try engine.renderOffline(256, to: block) == .success, block.frameLength == 256,
        let buffer = block.floatChannelData
      else { throw BuildError("Incomplete Massive X render") }
      for ch in 0..<2 {
        for sample in UnsafeBufferPointer(start: buffer[ch], count: 256) {
          guard sample.isFinite else { throw BuildError("Invalid audio") }
          peak = max(peak, abs(sample))
        }
      }
    }
    return peak
  }
  func settle() throws {
    _ = try run(24)
    RunLoop.current.run(until: Date(timeIntervalSinceNow: 0.08))
    _ = try run(24)
  }
  func configure(_ instance: AudioUnit?) throws -> [String: Any] {
    guard let unit = instance else { throw BuildError("Missing Audio Unit instance") }
    func checked(_ status: OSStatus) throws {
      if status != noErr { throw BuildError("Audio Unit error \(status)") }
    }
    let bytes = UInt32(MemoryLayout<Unmanaged<CFPropertyList>>.size)
    let input = state as CFPropertyList
    try withExtendedLifetime(input) {
      var value = Unmanaged.passUnretained(input)
      try checked(AudioUnitSetProperty(unit, kAudioUnitProperty_ClassInfo, 0, 0, &value, bytes))
    }
    RunLoop.current.run(until: Date(timeIntervalSinceNow: 0.65))
    synth.startNote(60, withVelocity: 1, onChannel: 0)
    _ = try run(3)
    synth.stopNote(60, onChannel: 0)
    _ = try run(320)
    try settle()
    for control in controls {
      let id = control.id
      var info = AudioUnitParameterInfo()
      var size = UInt32(MemoryLayout.size(ofValue: info))
      try checked(AudioUnitGetProperty(unit, kAudioUnitProperty_ParameterInfo, 0, id, &info, &size))
      let label = info.cfNameString?.takeUnretainedValue() as String? ?? ""
      if info.flags.contains(.flag_CFNameRelease) { info.cfNameString?.release() }
      guard label == control.label, info.minValue == 0, info.maxValue == 1 else {
        throw BuildError(
          "Expected \(control.label) (\(id)), found \(label). Check the base and AU version.")
      }
      if apply {
        try checked(AudioUnitSetParameter(unit, id, 0, 0, control.values[index], 0))
        if id == 432 { try settle() }  // Enabling unison makes its voice count available.
      }
    }
    try settle()
    for control in controls {
      var value: Float = 0
      try checked(AudioUnitGetParameter(unit, control.id, 0, 0, &value))
      guard abs(value - control.values[index]) < 0.0001
      else { throw BuildError("\(control.label) read \(value), expected \(control.values[index])") }
    }
    var saved: Unmanaged<CFPropertyList>?
    var size = bytes
    try checked(AudioUnitGetProperty(unit, kAudioUnitProperty_ClassInfo, 0, 0, &saved, &size))
    guard let result = saved?.takeRetainedValue() as? [String: Any]
    else { throw BuildError("Cannot get Massive X state") }
    return result
  }
  let result: [String: Any]
  #if compiler(>=6.4)
    if #available(macOS 27, *) {
      result = try synth.withAudioUnit { try configure($0) }
    } else {
      result = try configure(synth.audioUnit)
    }
  #else
    result = try configure(synth.audioUnit)
  #endif
  synth.startNote(40, withVelocity: 100, onChannel: 0)
  let peak = try run(90)
  synth.stopNote(40, onChannel: 0)
  guard peak > 0.00001 else { throw BuildError("Massive X played silence") }
  return result
}

func build(_ input: URL, _ folder: URL) throws {
  let files = FileManager.default
  let base = try readPreset(input)
  let controls = try loadControls()
  if files.fileExists(atPath: folder.path) {
    throw BuildError("Choose a new destination folder")
  }
  var spec = component
  guard AudioComponentFindNext(nil, &spec) != nil else {
    throw BuildError("Install the Massive X AU first")
  }
  _ = NSApplication.shared
  let parent = folder.deletingLastPathComponent()
  let stage = parent.appendingPathComponent(".massive-" + UUID().uuidString)
  try files.createDirectory(at: stage, withIntermediateDirectories: true)
  defer { try? files.removeItem(at: stage) }
  for (index, name) in ["VD Cinder", "VD Inferno"].enumerated() {
    let output = stage.appendingPathComponent(name + ".aupreset")
    var state = try autoreleasepool {
      try render(base, controls: controls, index: index, apply: true)
    }
    state["name"] = name
    try PropertyListSerialization.data(fromPropertyList: state, format: .xml, options: 0)
      .write(to: output, options: .withoutOverwriting)
    _ = try autoreleasepool {
      try render(readPreset(output), controls: controls, index: index, apply: false)
    }
    print("\(name) played and recalled \(controls.count) controls")
  }
  try files.moveItem(at: stage, to: folder)
  print("Built two local patches in \(folder.path)")
}

let args = Array(CommandLine.arguments.dropFirst())
if args == ["--help"] {
  print(usage)
  exit(0)
}
do {
  guard args.count == 2 else { throw BuildError(usage) }
  try build(URL(fileURLWithPath: args[0]), URL(fileURLWithPath: args[1], isDirectory: true))
} catch {
  FileHandle.standardError.write(Data("Massive X build failed: \(error)\n".utf8))
  exit(2)
}
