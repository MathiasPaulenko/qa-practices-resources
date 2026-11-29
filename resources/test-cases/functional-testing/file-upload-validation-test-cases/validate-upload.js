const fs = require('node:fs');
const path = require('node:path');

const DEFAULT_MAX_BYTES = 10 * 1024 * 1024;
const MAX_FILES = 5;

const MIME_BY_EXTENSION = {
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.png': 'image/png',
  '.pdf': 'application/pdf'
};

function bytesStartWith(buffer, bytes) {
  if (buffer.length < bytes.length) return false;
  return bytes.every((byte, index) => buffer[index] === byte);
}

function hasMagicBytes(extension, buffer) {
  if (extension === '.jpg' || extension === '.jpeg') {
    return bytesStartWith(buffer, [0xff, 0xd8, 0xff]);
  }
  if (extension === '.png') {
    return bytesStartWith(buffer, [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);
  }
  if (extension === '.pdf') {
    return buffer.subarray(0, 5).toString('latin1') === '%PDF-';
  }
  return false;
}

function looksStructurallyValid(extension, buffer) {
  if (extension === '.jpg' || extension === '.jpeg') {
    return buffer.length > 100 && buffer[buffer.length - 2] === 0xff && buffer[buffer.length - 1] === 0xd9;
  }
  if (extension === '.png') {
    return buffer.length > 100 && buffer.includes(Buffer.from('IEND'));
  }
  if (extension === '.pdf') {
    return buffer.length > 100 && buffer.includes(Buffer.from('%%EOF'));
  }
  return false;
}

function extensionOf(filename) {
  return path.posix.extname(filename.normalize('NFC')).toLowerCase();
}

function extensionChain(filename) {
  const base = path.posix.basename(filename.normalize('NFC'));
  const parts = base.split('.').filter(Boolean);
  return parts.slice(1).map((part) => `.${part.toLowerCase()}`);
}

function hasUnsafeFilename(filename) {
  const normalized = filename.normalize('NFC');
  return normalized.includes('\0') ||
    normalized.includes('/') ||
    normalized.includes('\\') ||
    normalized.split(/[\\/]/).some((part) => part === '..') ||
    normalized.startsWith('.');
}

function validateUpload(file, options = {}) {
  const maxBytes = options.maxBytes ?? DEFAULT_MAX_BYTES;
  const filename = file.name.normalize('NFC');
  const extension = extensionOf(filename);
  const errors = [];

  if (hasUnsafeFilename(file.name)) {
    errors.push({ code: 'UNSAFE_FILENAME', status: 400, field: 'file' });
  }

  if (extensionChain(filename).length > 1) {
    errors.push({ code: 'DOUBLE_EXTENSION', status: 400, field: 'file' });
  }

  if (!MIME_BY_EXTENSION[extension]) {
    errors.push({ code: 'UNSUPPORTED_EXTENSION', status: 415, field: 'file' });
  }

  if (file.buffer.length === 0) {
    errors.push({ code: 'FILE_EMPTY', status: 400, field: 'file' });
  }

  if (file.buffer.length > maxBytes) {
    errors.push({ code: 'FILE_TOO_LARGE', status: 413, field: 'file' });
  }

  const expectedMime = MIME_BY_EXTENSION[extension];
  if (expectedMime && file.mimeType !== expectedMime) {
    errors.push({ code: 'MIME_TYPE_MISMATCH', status: 415, field: 'file' });
  }

  if (expectedMime && file.buffer.length > 0 && !hasMagicBytes(extension, file.buffer)) {
    errors.push({ code: 'MAGIC_BYTES_MISMATCH', status: 415, field: 'file' });
  }

  if (expectedMime && file.buffer.length > 0 && hasMagicBytes(extension, file.buffer) && !looksStructurallyValid(extension, file.buffer)) {
    errors.push({ code: 'CORRUPT_FILE', status: 422, field: 'file' });
  }

  return {
    accepted: errors.length === 0,
    filename,
    extension,
    size: file.buffer.length,
    errors
  };
}

function validateBatch(files, options = {}) {
  const results = files.map((file) => validateUpload(file, options));
  if (files.length > (options.maxFiles ?? MAX_FILES)) {
    return {
      accepted: false,
      batchError: { code: 'TOO_MANY_FILES', status: 400, field: 'files' },
      results
    };
  }
  return {
    accepted: results.every((result) => result.accepted),
    batchError: null,
    results
  };
}

function loadFile(filePath) {
  const buffer = fs.readFileSync(filePath);
  const extension = extensionOf(path.basename(filePath));
  return {
    name: path.basename(filePath),
    mimeType: MIME_BY_EXTENSION[extension] ?? 'application/octet-stream',
    buffer
  };
}

if (require.main === module) {
  const filePath = process.argv[2];
  if (!filePath) {
    console.error('Usage: node validate-upload.js <file> [--max-bytes 10485760]');
    process.exit(2);
  }
  const maxBytesIndex = process.argv.indexOf('--max-bytes');
  const maxBytes = maxBytesIndex >= 0 ? Number(process.argv[maxBytesIndex + 1]) : DEFAULT_MAX_BYTES;
  const result = validateUpload(loadFile(filePath), { maxBytes });
  console.log(JSON.stringify(result, null, 2));
  process.exit(result.accepted ? 0 : 1);
}

module.exports = {
  DEFAULT_MAX_BYTES,
  MAX_FILES,
  validateUpload,
  validateBatch
};
