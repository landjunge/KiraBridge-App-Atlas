#!/usr/bin/osascript -l JavaScript
// Certificate Assistant's view of a certificate file. No keychain is read or written.
// Usage: certificate.js subject <der file>
ObjC.import('Foundation');
ObjC.import('Security');
ObjC.bindFunction('SecCertificateCreateWithData', ['id', ['void *', 'id']]);
ObjC.bindFunction('SecCertificateCopySubjectSummary', ['id', ['id']]);

function run(argv) {
  if (argv[0] !== 'subject') throw new Error('unknown operation');
  const data = $.NSData.dataWithContentsOfFile(argv[1]);
  if (data.isNil()) throw new Error('cannot read the file');
  const certificate = $.SecCertificateCreateWithData(null, data);
  if (!certificate || certificate.isNil()) throw new Error('not a DER certificate');
  return ObjC.unwrap($.SecCertificateCopySubjectSummary(certificate));
}
