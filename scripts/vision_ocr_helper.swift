// macOS Vision OCR helper for scanned textbook PDFs (optional fallback).
//
// Build:
//   swiftc -O scripts/vision_ocr_helper.swift -o /tmp/vision_pdf_ocr
// Usage:
//   /tmp/vision_pdf_ocr <input.pdf> <first_page_1based> <last_page_1based> [dpi]
//
// Output: UTF-8 text with "<<<PAGE n>>>" separators. Two-column aware ordering:
// left column first, then right column; top-to-bottom inside each column.
// Requires macOS 12+ / Xcode Command Line Tools (Vision + PDFKit).

import Foundation
import Vision
import PDFKit
import AppKit

let args = Array(CommandLine.arguments.dropFirst())
guard args.count >= 3,
      let pdf = PDFDocument(url: URL(fileURLWithPath: args[0])),
      let start = Int(args[1]), let end = Int(args[2]) else {
    FileHandle.standardError.write(
        "usage: vision_pdf_ocr <pdf> <startPage1Based> <endPage1Based> [dpi]\n".data(using: .utf8)!)
    exit(2)
}
let dpi = args.count >= 4 ? (Double(args[3]) ?? 220.0) : 220.0
// 初中词汇表：按识别框中心是否越过页宽一半分栏，避免长词条跨界导致串行。
// 默认仍为 legacy（左边缘 < 0.46），保持高中 OCR 行为不变。
let centerColumns = args.count >= 5 && args[4] == "center-columns"
let scale = dpi / 72.0

for pno in start...end {
    guard pno >= 1 && pno <= pdf.pageCount, let page = pdf.page(at: pno - 1) else { continue }
    let bounds = page.bounds(for: .mediaBox)
    let w = max(1, Int(bounds.width * scale))
    let h = max(1, Int(bounds.height * scale))
    guard let ctx = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8,
                              bytesPerRow: 0, space: CGColorSpaceCreateDeviceRGB(),
                              bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else { continue }
    ctx.setFillColor(CGColor(red: 1, green: 1, blue: 1, alpha: 1))
    ctx.fill(CGRect(x: 0, y: 0, width: w, height: h))
    ctx.scaleBy(x: scale, y: scale)
    page.draw(with: .mediaBox, to: ctx)
    guard let cg = ctx.makeImage() else { continue }

    let req = VNRecognizeTextRequest()
    req.recognitionLevel = .accurate
    req.usesLanguageCorrection = true
    req.recognitionLanguages = ["zh-Hans", "en-US"]
    let handler = VNImageRequestHandler(cgImage: cg, options: [:])
    do {
        try handler.perform([req])
    } catch {
        print("[OCR ERR p\(pno)] \(error)")
        continue
    }

    print("\n<<<PAGE \(pno)>>>")
    let obs = req.results ?? []
    let sorted = obs.sorted { a, b in
        // Vocabulary/contents pages are two-column: classify by left edge.
        let ac = centerColumns ? (a.boundingBox.midX < 0.50 ? 0 : 1)
                               : (a.boundingBox.minX < 0.46 ? 0 : 1)
        let bc = centerColumns ? (b.boundingBox.midX < 0.50 ? 0 : 1)
                               : (b.boundingBox.minX < 0.46 ? 0 : 1)
        if ac != bc { return ac < bc }
        let ay = a.boundingBox.midY, by = b.boundingBox.midY
        if abs(ay - by) > 0.010 { return ay > by }
        return a.boundingBox.minX < b.boundingBox.minX
    }
    for o in sorted {
        if let s = o.topCandidates(1).first?.string { print(s) }
    }
    fflush(stdout)
}
