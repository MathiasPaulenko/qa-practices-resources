import { formatProbeReport, runProbes, startLab } from './harness.mjs';

const blocks = [];

for (const mode of ['vulnerable', 'fixed']) {
  const lab = await startLab({ mode, port: 0 });
  try {
    const results = await runProbes(lab.baseUrl);
    blocks.push(formatProbeReport(mode, results));
  } finally {
    await lab.close();
  }
}

process.stdout.write(`api-security-release-gate probe\n${blocks.join('\n\n')}\n`);
