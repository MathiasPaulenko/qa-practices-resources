const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { validateUpload, validateBatch, DEFAULT_MAX_BYTES } = require('./validate-upload');

function fixture(name, mimeType) {
  return {
    name,
    mimeType,
    buffer: fs.readFileSync(path.join(__dirname, 'fixtures', name))
  };
}

function codes(result) {
  return result.errors.map((error) => error.code);
}

test('accepts a valid JPEG upload', () => {
  const result = validateUpload(fixture('photo.jpg', 'image/jpeg'));
  assert.equal(result.accepted, true);
  assert.deepEqual(result.errors, []);
});

test('accepts a file exactly at its configured byte limit', () => {
  const file = fixture('photo.jpg', 'image/jpeg');
  const result = validateUpload(file, { maxBytes: file.buffer.length });
  assert.equal(result.accepted, true);
  assert.equal(result.size, file.buffer.length);
});

test('normalizes a mixed-case extension before validation', () => {
  const file = fixture('photo.jpg', 'image/jpeg');
  file.name = 'SCAN.JPG';
  const result = validateUpload(file);
  assert.equal(result.accepted, true);
  assert.equal(result.extension, '.jpg');
});

test('rejects a zero-byte file as FILE_EMPTY', () => {
  const result = validateUpload(fixture('empty.pdf', 'application/pdf'));
  assert.equal(result.accepted, false);
  assert.ok(codes(result).includes('FILE_EMPTY'));
});

test('rejects a file one byte over the configured limit', () => {
  const result = validateUpload({
    name: 'document.pdf',
    mimeType: 'application/pdf',
    buffer: Buffer.alloc(DEFAULT_MAX_BYTES + 1, 0x61)
  });
  assert.equal(result.accepted, false);
  assert.ok(codes(result).includes('FILE_TOO_LARGE'));
});

test('rejects executable bytes renamed as a JPEG', () => {
  const result = validateUpload(fixture('evil.jpg', 'image/jpeg'));
  assert.equal(result.accepted, false);
  assert.ok(codes(result).includes('MAGIC_BYTES_MISMATCH'));
});

test('rejects a MIME type that contradicts the extension', () => {
  const result = validateUpload(fixture('photo.jpg', 'image/png'));
  assert.equal(result.accepted, false);
  assert.ok(codes(result).includes('MIME_TYPE_MISMATCH'));
});

test('rejects a double extension before trusting the filename', () => {
  const file = fixture('photo.jpg', 'image/jpeg');
  file.name = 'photo.jpg.png';
  file.mimeType = 'image/png';
  const result = validateUpload(file);
  assert.equal(result.accepted, false);
  assert.ok(codes(result).includes('DOUBLE_EXTENSION'));
});

test('rejects path traversal in the multipart filename', () => {
  const file = fixture('document.pdf', 'application/pdf');
  file.name = '../../document.pdf';
  const result = validateUpload(file);
  assert.equal(result.accepted, false);
  assert.ok(codes(result).includes('UNSAFE_FILENAME'));
});

test('accepts a batch exactly at the maximum file count', () => {
  const file = fixture('photo.jpg', 'image/jpeg');
  const result = validateBatch(Array.from({ length: 5 }, () => file));
  assert.equal(result.accepted, true);
  assert.equal(result.batchError, null);
  assert.equal(result.results.length, 5);
});

test('rejects a batch over the maximum file count', () => {
  const file = fixture('photo.jpg', 'image/jpeg');
  const result = validateBatch(Array.from({ length: 6 }, () => file));
  assert.equal(result.accepted, false);
  assert.equal(result.batchError.code, 'TOO_MANY_FILES');
});

test('accepts a Unicode filename after NFC normalization', () => {
  const file = fixture('photo.jpg', 'image/jpeg');
  file.name = 'cafe\u0301-photo.jpg';
  const result = validateUpload(file);
  assert.equal(result.accepted, true);
  assert.equal(result.filename, 'café-photo.jpg'.normalize('NFC'));
});

test('rejects a truncated image as CORRUPT_FILE', () => {
  const result = validateUpload(fixture('truncated.png', 'image/png'));
  assert.equal(result.accepted, false);
  assert.ok(codes(result).includes('CORRUPT_FILE'));
});
