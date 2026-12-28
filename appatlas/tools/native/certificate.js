#!/usr/bin/osascript -l JavaScript
// Certificate Assistant's view of a certificate file. No keychain is read or written.
// Usage: certificate.js subject <der file>
ObjC.import('Foundation');
ObjC.import('Security');
ObjC.bindFunction('SecCertificateCreateWithData', ['id', ['void *', 'id']]);
ObjC.bindFunction('SecCertificateCopySubjectSummary', ['id', ['id']]);

ObjC.import('stdlib');

function fail(reason) {
  $.NSFileHandle.fileHandleWithStandardError.writeData($(reason + '\n').dataUsingEncoding($.NSUTF8StringEncoding));
  $.exit(1);
}

function run(argv) {
  if (argv.length !== 2 || argv[0] !== 'subject') fail('unknown operation');
  const data = $.NSData.dataWithContentsOfFile(argv[1]);
  if (data.isNil()) fail('cannot read the file');
  const certificate = $.SecCertificateCreateWithData(null, data);
  if (!certificate || certificate.isNil()) fail('not a DER certificate');
  return ObjC.unwrap($.SecCertificateCopySubjectSummary(certificate));
}
