#!/usr/bin/swift
// Offline AUv3 host for a bounded WAV file. No external MIDI routing.
import AVFoundation

func fail(_ reason: String) -> Never {
    FileHandle.standardError.write(Data((reason + "\n").utf8))
    exit(1)
}

func code(_ value: String) -> UInt32 {
    value.utf8.reduce(0) { $0 << 8 | UInt32($1) }
}

let raw = CommandLine.arguments
let args = raw.first?.hasSuffix("/swift-frontend") == true && raw.contains("-interpret")
    ? Array(raw.drop(while: { $0 != "--" })) : raw
guard args.count == 6, args[1] == "events" else { fail("expected events and four arguments") }
let settings = [("gate=", "Gate Threshold", -80...0), ("input=", "Input Gain", -24...6),
                ("velocity=", "Velocity Gain", 0...100)]
let values: [Int] = settings.enumerated().map { index, spec in
    let arg = args[index + 3]
    guard arg.hasPrefix(spec.0), let value = Int(arg.dropFirst(spec.0.count)),
          spec.2.contains(value) else { fail("invalid parameter") }
    return value
}
let url = URL(fileURLWithPath: args[2])
guard url.pathExtension.lowercased() == "wav",
      let header = try? FileHandle(forReadingFrom: url).read(upToCount: 12),
      header.starts(with: "RIFF".utf8), header.suffix(4).elementsEqual("WAVE".utf8),
      let source = try? AVAudioFile(forReading: url),
      (1...2).contains(source.processingFormat.channelCount),
      source.processingFormat.sampleRate == 48000, (1...1440000).contains(source.length),
      let audio = AVAudioPCMBuffer(pcmFormat: source.processingFormat,
                                   frameCapacity: AVAudioFrameCount(source.length)),
      (try? source.read(into: audio)) != nil, audio.frameLength == source.length,
      let channels = audio.floatChannelData else { fail("expected 48 kHz mono/stereo WAV up to 30 s") }

let d = AudioComponentDescription(componentType: code("aumi"), componentSubType: code("a2mc"),
    componentManufacturer: code("BBrs"), componentFlags: 0, componentFlagsMask: 0)
let units = AVAudioUnitComponentManager.shared().components(matching: d)
guard units.count == 1, units[0].name == "A2M", units[0].manufacturerName == "beat bars"
else { fail("A2M unavailable or ambiguous") }

AUAudioUnit.instantiate(with: d, options: .loadOutOfProcess) { instance, _ in
    guard let unit = instance, let params = unit.parameterTree?.allParameters,
          unit.inputBusses.count == 1, unit.outputBusses.count == 1,
          unit.midiOutputNames == ["A2M"] else { fail("incompatible A2M") }
    for (index, setting) in settings.enumerated() {
        guard let p = params.first(where: { $0.displayName == setting.1 }) else { fail("parameter missing") }
        p.value = Float(values[index])
        guard p.value == Float(values[index]) else { fail("parameter mismatch") }
    }
    let format = unit.inputBusses[0].format
    let frames: UInt32 = 512
    guard format.sampleRate == 48000, format.channelCount == 2, !format.isInterleaved,
          format.commonFormat == .pcmFormatFloat32,
          let out = AVAudioPCMBuffer(pcmFormat: unit.outputBusses[0].format, frameCapacity: frames)
    else { fail("unsupported format") }
    out.frameLength = frames
    unit.maximumFramesToRender = frames
    var events = [String]()
    var start = 0
    unit.midiOutputEventBlock = { _, _, size, bytes in
        if size == 3 {
            let status = bytes[0] & 0xf0
            if status == 0x80 || status == 0x90 {
                let kind = status == 0x90 && bytes[2] > 0 ? "on" : "off"
                events.append("\(start) \(kind) \(bytes[1]) \(bytes[2])")
            }
        }
        return 0
    }
    do { try unit.allocateRenderResources() } catch { fail("cannot allocate render resources") }
    let render = unit.renderBlock
    let end = Int(audio.frameLength)
    while start < end + 24000 {
        var time = AudioTimeStamp()
        time.mSampleTime = Double(start)
        time.mFlags = .sampleTimeValid
        var flags = AudioUnitRenderActionFlags()
        let status = render(&flags, &time, frames, 0, out.mutableAudioBufferList) { _, _, count, _, input in
            for (i, b) in UnsafeMutableAudioBufferListPointer(input).enumerated() {
                guard let data = b.mData, b.mDataByteSize >= count * 4 else { return -1 }
                let samples = data.assumingMemoryBound(to: Float.self)
                let src = channels[i % Int(audio.format.channelCount)]
                let copied = max(0, min(Int(count), end - start))
                if copied > 0 { samples.update(from: src + start, count: copied) }
                (samples + copied).update(repeating: 0, count: Int(count) - copied)
            }
            return 0
        }
        guard status == 0 else { fail("render failed") }
        start += Int(frames)
    }
    unit.deallocateRenderResources()
    print("frame_48000_block512 event note velocity")
    for event in events { print(event) }
    exit(0)
}
DispatchQueue.main.asyncAfter(deadline: .now()+10) { fail("A2M timeout") }
RunLoop.main.run()
