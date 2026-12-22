import { spawnSync } from 'node:child_process';
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { Readable } from 'node:stream';
import { pipeline } from 'node:stream/promises';
import { fileURLToPath } from 'node:url';
import zlib from 'node:zlib';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const version = '13.5.0';
const releaseUrl = 'https://github.com/Kong/insomnia/releases/download/core%4013.5.0';

// Digests calculated locally on 2026-12-22 from the official Kong/insomnia core@13.5.0
// release assets. The values were also checked against the GitHub release asset metadata;
// the Linux archive digest matches the one already pinned in .github/workflows/api-client-matrix.yml.
const assets = {
  windows: {
    file: 'inso-windows-13.5.0.zip',
    archiveSha256: '74e090c3b9b18106e2e78f4e09e87391f2ffa6887ce0bebfeed454786b782b3d',
    binarySha256: '9901f8f78901487e23703dd8ca8760e16cc1cdd4dc1b74f3de82f445b17ab410',
    binaryName: 'inso.exe',
    archiveType: 'zip',
  },
  linux: {
    file: 'inso-linux-x64-13.5.0.tar.xz',
    archiveSha256: '08d58d30b7fe046ff6a41f60bace308df71a2532e193c5a165dc4557fca5d5e2',
    binarySha256: 'f15f727a93c9af283aa80be17c584afe587445691456f475f3a628c94cedff8c',
    binaryName: 'inso',
    archiveType: 'tar.xz',
  },
  macos: {
    file: 'inso-macos-13.5.0.zip',
    archiveSha256: '01c2945eb535293db55240f1ede0ba83e6311863c514857ee5824df759ce3755',
    binarySha256: 'b32f0d530d17b6ffb5cdf0283caca36d5f32135060324f444b914f85c7652584',
    binaryName: 'inso',
    archiveType: 'zip',
  },
};

function assetForCurrentPlatform() {
  if (process.platform === 'win32' && process.arch === 'x64') return assets.windows;
  if (process.platform === 'linux' && process.arch === 'x64') return assets.linux;
  if (process.platform === 'darwin' && process.arch === 'x64') return assets.macos;
  throw new Error(
    `unsupported platform/architecture for the official Inso ${version} assets: ${process.platform}/${process.arch}. ` +
    'This installer supports win32/x64, linux/x64 and darwin/x64. The upstream macOS zip contains an x86_64 binary, not a universal or arm64 one.',
  );
}

async function sha256File(file) {
  return new Promise((resolve, reject) => {
    const hash = crypto.createHash('sha256');
    const stream = fs.createReadStream(file);
    stream.on('data', (chunk) => hash.update(chunk));
    stream.on('error', reject);
    stream.on('end', () => resolve(hash.digest('hex')));
  });
}

async function download(url, destination) {
  const response = await fetch(url, { redirect: 'follow' });
  if (!response.ok) {
    throw new Error(`download failed with HTTP ${response.status}: ${url}`);
  }
  if (!response.body) {
    throw new Error(`download returned no body: ${url}`);
  }
  await pipeline(Readable.fromWeb(response.body), fs.createWriteStream(destination));
}

function readUInt16(buffer, offset) {
  return buffer.readUInt16LE(offset);
}

function readUInt32(buffer, offset) {
  return buffer.readUInt32LE(offset);
}

function findEndOfCentralDirectory(fd, size) {
  const tailSize = Math.min(size, 22 + 65535);
  const tailStart = size - tailSize;
  const tail = Buffer.alloc(tailSize);
  fs.readSync(fd, tail, 0, tailSize, tailStart);
  for (let offset = tailSize - 22; offset >= 0; offset -= 1) {
    if (tail.readUInt32LE(offset) === 0x06054b50) return tailStart + offset;
  }
  throw new Error('invalid zip archive: end of central directory not found');
}

function centralDirectoryEntry(fd, size) {
  const eocdOffset = findEndOfCentralDirectory(fd, size);
  const eocd = Buffer.alloc(22);
  fs.readSync(fd, eocd, 0, 22, eocdOffset);

  const entries = readUInt16(eocd, 10);
  const centralSize = readUInt32(eocd, 12);
  const centralOffset = readUInt32(eocd, 16);
  if (entries !== 1) throw new Error(`invalid Inso zip: expected one file, found ${entries}`);
  if (centralSize === 0xffffffff || centralOffset === 0xffffffff) {
    throw new Error('zip64 archives are not supported by this installer');
  }

  const central = Buffer.alloc(centralSize);
  fs.readSync(fd, central, 0, centralSize, centralOffset);
  if (readUInt32(central, 0) !== 0x02014b50) {
    throw new Error('invalid zip archive: central directory header not found');
  }

  const compressedSize = readUInt32(central, 20);
  const uncompressedSize = readUInt32(central, 24);
  if (compressedSize === 0xffffffff || uncompressedSize === 0xffffffff) {
    throw new Error('zip64 archives are not supported by this installer');
  }

  const nameLength = readUInt16(central, 28);
  return {
    compression: readUInt16(central, 10),
    compressedSize,
    uncompressedSize,
    localHeaderOffset: readUInt32(central, 42),
    name: central.subarray(46, 46 + nameLength).toString('utf8'),
  };
}

async function extractZipBinary(archive, stagingDir, expectedName) {
  const fd = fs.openSync(archive, 'r');
  try {
    const size = fs.fstatSync(fd).size;
    const entry = centralDirectoryEntry(fd, size);

    if (entry.name !== expectedName) {
      throw new Error(`invalid Inso zip: expected member ${expectedName}, found ${entry.name}`);
    }

    const local = Buffer.alloc(30);
    fs.readSync(fd, local, 0, 30, entry.localHeaderOffset);
    if (readUInt32(local, 0) !== 0x04034b50) {
      throw new Error('invalid zip archive: local file header not found');
    }
    const localNameLength = readUInt16(local, 26);
    const localExtraLength = readUInt16(local, 28);
    const dataStart = entry.localHeaderOffset + 30 + localNameLength + localExtraLength;
    const dataEnd = dataStart + entry.compressedSize - 1;

    const output = path.join(stagingDir, expectedName);
    const source = fs.createReadStream(archive, { start: dataStart, end: dataEnd });
    if (entry.compression === 8) {
      await pipeline(source, zlib.createInflateRaw(), fs.createWriteStream(output));
    } else if (entry.compression === 0) {
      await pipeline(source, fs.createWriteStream(output));
    } else {
      throw new Error(`unsupported zip compression method ${entry.compression}`);
    }

    const written = fs.statSync(output).size;
    if (written !== entry.uncompressedSize) {
      throw new Error(`extracted size mismatch: expected ${entry.uncompressedSize}, got ${written}`);
    }
    return output;
  } finally {
    fs.closeSync(fd);
  }
}

function extractTarXzBinary(archive, stagingDir, expectedName) {
  const list = spawnSync('tar', ['-tJf', archive], { encoding: 'utf8' });
  if (list.status !== 0) {
    throw new Error(`tar listing failed: ${list.stderr || list.stdout}`);
  }
  const entries = list.stdout.split(/\r?\n/).filter(Boolean);
  if (entries.length !== 1 || entries[0] !== expectedName) {
    throw new Error(`invalid Inso tar.xz: expected only ${expectedName}, found ${entries.join(', ')}`);
  }

  const extract = spawnSync('tar', ['-xJf', archive, '-C', stagingDir], { encoding: 'utf8' });
  if (extract.status !== 0) {
    throw new Error(`tar extraction failed: ${extract.stderr || extract.stdout}`);
  }
  const output = path.join(stagingDir, expectedName);
  if (!fs.existsSync(output)) {
    throw new Error(`tar extraction did not produce ${expectedName}`);
  }
  return output;
}

async function main() {
  const spec = assetForCurrentPlatform();
  const toolsDir = path.join(root, 'tools', `inso-${version}`);
  const target = path.join(toolsDir, spec.binaryName);

  if (fs.existsSync(target)) {
    const existingDigest = await sha256File(target);
    if (existingDigest === spec.binarySha256) {
      console.log(`Inso ${version} is already installed at ${path.relative(root, target)}; verified binary SHA-256, skipping download`);
      return;
    }
    console.warn(`existing ${spec.binaryName} digest ${existingDigest} does not match the pinned binary digest; replacing it`);
  }

  fs.mkdirSync(toolsDir, { recursive: true });
  const stagingDir = fs.mkdtempSync(path.join(toolsDir, '.inso-setup-'));
  try {
    const archive = path.join(stagingDir, spec.file);
    const url = `${releaseUrl}/${spec.file}`;
    console.log(`downloading ${spec.file} for ${process.platform}/${process.arch}`);
    await download(url, archive);

    const archiveDigest = await sha256File(archive);
    if (archiveDigest !== spec.archiveSha256) {
      throw new Error(`SHA-256 mismatch for ${spec.file}: expected ${spec.archiveSha256}, got ${archiveDigest}; nothing was installed`);
    }
    console.log(`verified archive SHA-256: ${archiveDigest}`);

    const extracted = spec.archiveType === 'zip'
      ? await extractZipBinary(archive, stagingDir, spec.binaryName)
      : extractTarXzBinary(archive, stagingDir, spec.binaryName);
    const binaryDigest = await sha256File(extracted);
    if (binaryDigest !== spec.binarySha256) {
      throw new Error(`SHA-256 mismatch for extracted ${spec.binaryName}: expected ${spec.binarySha256}, got ${binaryDigest}; nothing was installed`);
    }

    fs.rmSync(target, { force: true });
    fs.renameSync(extracted, target);
    if (process.platform !== 'win32') {
      fs.chmodSync(target, 0o755);
    }
    console.log(`verified binary SHA-256: ${binaryDigest}`);
    console.log(`installed Inso ${version} at ${path.relative(root, target)}`);
  } finally {
    fs.rmSync(stagingDir, { recursive: true, force: true });
  }
}

main().catch((error) => {
  console.error(`setup:inso failed: ${error.message}`);
  process.exitCode = 1;
});
