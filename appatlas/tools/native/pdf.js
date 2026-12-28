#!/usr/bin/osascript -l JavaScript
// Preview's PDF work through PDFKit. Usage: pdf.js <operation> <values...>
ObjC.import('AppKit');
ObjC.import('Quartz');

function open(path) {
  const document = $.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath(path));
  if (document.isNil() || document.isLocked) throw new Error('not a readable PDF');
  return document;
}

function page(document, number) {
  const n = Number(number);
  if (!(Number.isInteger(n) && n >= 1 && n <= Number(document.pageCount))) throw new Error('no such page');
  return document.pageAtIndex(n - 1);
}

function save(document, target) {
  if (!document.writeToFile(target)) throw new Error('could not write');
}

const OPERATIONS = {
  'page-count': (source) => String(Number(open(source).pageCount)),
  'page-text': (source, number) => ObjC.unwrap(page(open(source), number).string),
  'merge': (first, second, target) => {
    const document = open(first), more = open(second);
    for (let i = 0; i < Number(more.pageCount); i++) {
      document.insertPageAtIndex(more.pageAtIndex(i), document.pageCount);
    }
    save(document, target);
  },
  'extract': (source, from, to, target) => {
    const document = open(source), part = $.PDFDocument.alloc.init;
    page(document, from);
    page(document, to);
    if (Number(to) < Number(from)) throw new Error('empty range');
    for (let n = Number(from); n <= Number(to); n++) {
      part.insertPageAtIndex(page(document, n), part.pageCount);
    }
    save(part, target);
  },
  'rotate': (source, number, degrees, target) => {
    const document = open(source), one = page(document, number);
    one.rotation = (Number(one.rotation) + Number(degrees)) % 360;
    save(document, target);
  },
  'render': (source, number, width, target) => {
    const one = page(open(source), number), box = one.boundsForBox(0), w = Number(width);
    // PDFKit rotates while drawing, but boundsForBox returns the unrotated media box.
    const turned = Math.abs(Number(one.rotation)) % 180 === 90;
    const scale = w / (turned ? box.size.height : box.size.width);
    const h = Math.max(1, Math.round(scale * (turned ? box.size.width : box.size.height)));
    const bitmap = $.NSBitmapImageRep.alloc
      .initWithBitmapDataPlanesPixelsWidePixelsHighBitsPerSampleSamplesPerPixelHasAlphaIsPlanarColorSpaceNameBytesPerRowBitsPerPixel(
        null, w, h, 8, 4, true, false, $.NSCalibratedRGBColorSpace, 0, 0);
    const context = $.NSGraphicsContext.graphicsContextWithBitmapImageRep(bitmap);
    $.NSGraphicsContext.saveGraphicsState;
    $.NSGraphicsContext.setCurrentContext(context);
    $.NSColor.whiteColor.setFill;
    $.NSRectFill($.NSMakeRect(0, 0, w, h));
    const transform = $.NSAffineTransform.transform;
    transform.scaleBy(scale);
    transform.concat;
    one.drawWithBoxToContext(0, context.CGContext);
    $.NSGraphicsContext.restoreGraphicsState;
    const png = bitmap.representationUsingTypeProperties(4, $.NSDictionary.dictionary);
    if (!png.writeToFileAtomically(target, true)) throw new Error('could not write');
  },
};

function run(argv) {
  const operation = OPERATIONS[argv[0]];
  if (!operation) throw new Error('unknown operation');
  return operation(...argv.slice(1));
}
