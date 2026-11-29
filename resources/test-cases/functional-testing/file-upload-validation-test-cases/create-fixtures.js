const fs = require('node:fs');
const path = require('node:path');

const fixturesDir = path.join(__dirname, 'fixtures');
fs.mkdirSync(fixturesDir, { recursive: true });

function padded(parts, size) {
  const buffer = Buffer.concat(parts.map((part) => Buffer.isBuffer(part) ? part : Buffer.from(part)));
  if (buffer.length >= size) return buffer;
  return Buffer.concat([buffer, Buffer.alloc(size - buffer.length, 0x61)]);
}

function paddedWithTail(parts, tail, size) {
  const head = Buffer.concat(parts.map((part) => Buffer.isBuffer(part) ? part : Buffer.from(part)));
  const end = Buffer.isBuffer(tail) ? tail : Buffer.from(tail);
  const fillerLength = Math.max(0, size - head.length - end.length);
  return Buffer.concat([head, Buffer.alloc(fillerLength, 0x61), end]);
}

function writeFixture(name, buffer) {
  fs.writeFileSync(path.join(fixturesDir, name), buffer);
}

writeFixture('photo.jpg', paddedWithTail([Buffer.from([0xff, 0xd8, 0xff, 0xe0]), 'VALID-JPEG-DATA'], Buffer.from([0xff, 0xd9]), 2048));
writeFixture('image.png', padded([Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]), 'VALID-PNG-DATA', 'IEND'], 2048));
writeFixture('document.pdf', padded(['%PDF-1.4\n1 0 obj\n<<>>\nendobj\n', 'PDF-DATA', '\n%%EOF\n'], 2048));
writeFixture('empty.pdf', Buffer.alloc(0));
writeFixture('evil.jpg', padded([Buffer.from([0x4d, 0x5a, 0x90, 0x00]), 'FAKE-EXECUTABLE'], 2048));
writeFixture('truncated.png', Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]));
writeFixture('large.bin', Buffer.alloc(10 * 1024 * 1024 + 1, 0x62));

console.log('Fixtures written to', fixturesDir);
