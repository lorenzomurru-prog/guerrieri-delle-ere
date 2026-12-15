// Ricodifica un mp4 in H.264 con bitrate scelto. Uso: swift enc.swift in.mp4 out.mp4 larghezza altezza kbps
import AVFoundation
let a = CommandLine.arguments
let src = AVURLAsset(url: URL(fileURLWithPath: a[1])), outURL = URL(fileURLWithPath: a[2])
let W = Int(a[3])!, H = Int(a[4])!, kbps = Int(a[5])!
try? FileManager.default.removeItem(at: outURL)
let reader = try! AVAssetReader(asset: src), writer = try! AVAssetWriter(outputURL: outURL, fileType: .mp4)
writer.shouldOptimizeForNetworkUse = true
let vt = src.tracks(withMediaType: .video)[0]
let vOut = AVAssetReaderTrackOutput(track: vt, outputSettings: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange])
reader.add(vOut)
let vIn = AVAssetWriterInput(mediaType: .video, outputSettings: [AVVideoCodecKey: AVVideoCodecType.h264, AVVideoWidthKey: W, AVVideoHeightKey: H,
  AVVideoCompressionPropertiesKey: [AVVideoAverageBitRateKey: kbps*1000, AVVideoProfileLevelKey: AVVideoProfileLevelH264HighAutoLevel, AVVideoMaxKeyFrameIntervalKey: 96]])
vIn.transform = vt.preferredTransform; writer.add(vIn)
var aOut: AVAssetReaderTrackOutput? = nil, aIn: AVAssetWriterInput? = nil
if let at = src.tracks(withMediaType: .audio).first {
  aOut = AVAssetReaderTrackOutput(track: at, outputSettings: [AVFormatIDKey: kAudioFormatLinearPCM]); reader.add(aOut!)
  aIn = AVAssetWriterInput(mediaType: .audio, outputSettings: [AVFormatIDKey: kAudioFormatMPEG4AAC, AVNumberOfChannelsKey: 2, AVSampleRateKey: 44100, AVEncoderBitRateKey: 96000]); writer.add(aIn!)
}
reader.startReading(); writer.startWriting(); writer.startSession(atSourceTime: .zero)
let g = DispatchGroup()
func pump(_ i: AVAssetWriterInput, _ o: AVAssetReaderTrackOutput, _ name: String) {
  g.enter(); i.requestMediaDataWhenReady(on: DispatchQueue(label: name)) {
    while i.isReadyForMoreMediaData { if let s = o.copyNextSampleBuffer() { i.append(s) } else { i.markAsFinished(); g.leave(); return } } }
}
pump(vIn, vOut, "v"); if let ai = aIn, let ao = aOut { pump(ai, ao, "a") }
g.wait(); let sem = DispatchSemaphore(value: 0); writer.finishWriting { sem.signal() }; sem.wait()
print(writer.status == .completed ? "ok" : "ERR \(String(describing: writer.error))")
