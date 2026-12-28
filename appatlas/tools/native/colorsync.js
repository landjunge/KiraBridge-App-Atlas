#!/usr/bin/osascript -l JavaScript
// ColorSync Utility's profile facts. Usage: colorsync.js <name|model|components> <profile>
ObjC.import('AppKit');
ObjC.import('stdlib');

function fail(reason) {
  $.NSFileHandle.fileHandleWithStandardError.writeData($(reason + '\n').dataUsingEncoding($.NSUTF8StringEncoding));
  $.exit(1);
}

const MODELS = { 0: 'GRAY', 1: 'RGB', 2: 'CMYK', 3: 'Lab' };

function run(argv) {
  const data = $.NSData.dataWithContentsOfFile(argv[1]);
  if (data.isNil()) fail('cannot read the profile');
  // AppKit answers with a stand-in for any bytes, so the header is checked first.
  const signature = $.NSString.alloc.initWithDataEncoding(
    data.length < 132 ? $.NSData.data : data.subdataWithRange($.NSMakeRange(36, 4)), 1);
  if (ObjC.unwrap(signature) !== 'acsp') fail('not a colour profile');
  const space = $.NSColorSpace.alloc.initWithICCProfileData(data);
  if (space.isNil()) fail('not a colour profile');
  if (argv[0] === 'name') return ObjC.unwrap(space.localizedName);
  if (argv[0] === 'model') return MODELS[Number(space.colorSpaceModel)] || 'other';
  if (argv[0] === 'components') return String(Number(space.numberOfColorComponents));
  fail('unknown operation');
}
