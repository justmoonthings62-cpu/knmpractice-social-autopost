#!/usr/bin/env node
/**
 * 100% Commercial-Safe Offline Neural TTS Batch Worker (sherpa-onnx-node, Apache-2.0).
 * Reuses already-downloaded local Piper models from sibling JMT projects when present,
 * or downloads verified Public Domain / CC0 models on demand.
 *
 * Usage: node engine/offline_tts.mjs <jobs.json>
 * jobs.json: [{ "voice": "es_mx"|"nl_female"|"nl_male"|"en_us", "speed": 1.0, "text": "...", "outWav": "..." }]
 */

import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import sherpaOnnx from 'sherpa-onnx-node';

const { OfflineTts } = sherpaOnnx;

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, '..');
const MODELS_ROOT = path.join(REPO_ROOT, 'models', 'tts');

const SHARED_DIRS = [
  '/Users/diyawadhwani/Documents/JMT_PROJECTS/Spanish_Dutch_A0/models/tts',
  '/Users/diyawadhwani/Documents/Course_creator/models/tts',
];

const VOICE_PROFILES = {
  es_mx: {
    dirName: 'vits-piper-es_MX-ald-medium',
    onnxFile: 'es_MX-ald-medium.onnx',
    license: 'Unlicense (Public Domain)',
    url: 'https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/vits-piper-es_MX-ald-medium.tar.bz2',
  },
  nl_female: {
    dirName: 'vits-piper-nl_NL-ronnie-medium',
    onnxFile: 'nl_NL-ronnie-medium.onnx',
    license: 'CC0 (Public Domain)',
    url: 'https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/vits-piper-nl_NL-ronnie-medium.tar.bz2',
  },
  nl_male: {
    dirName: 'vits-piper-nl_NL-pim-medium',
    onnxFile: 'nl_NL-pim-medium.onnx',
    license: 'CC0 (Public Domain)',
    url: 'https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/vits-piper-nl_NL-pim-medium.tar.bz2',
  },
  en_us: {
    dirName: 'vits-piper-en_US-lessac-medium',
    onnxFile: 'en_US-lessac-medium.onnx',
    license: 'MIT / Public Domain',
    url: 'https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/vits-piper-en_US-lessac-medium.tar.bz2',
  },
};

function ensureModel(voiceKey) {
  const spec = VOICE_PROFILES[voiceKey] || VOICE_PROFILES.en_us;

  for (const sharedBase of SHARED_DIRS) {
    const candidate = path.join(sharedBase, spec.dirName);
    if (fs.existsSync(path.join(candidate, spec.onnxFile))) {
      return { dir: candidate, onnxFile: spec.onnxFile };
    }
  }

  const targetDir = path.join(MODELS_ROOT, spec.dirName);
  const onnxPath = path.join(targetDir, spec.onnxFile);
  if (fs.existsSync(onnxPath)) {
    return { dir: targetDir, onnxFile: spec.onnxFile };
  }

  fs.mkdirSync(MODELS_ROOT, { recursive: true });
  const archive = path.join(MODELS_ROOT, `${spec.dirName}.tar.bz2`);
  console.log(`  ↓ Downloading ${spec.dirName} (${spec.license})...`);
  execFileSync('curl', ['-L', '--fail', '-o', archive, spec.url], { stdio: 'inherit' });
  execFileSync('tar', ['-xjf', archive, '-C', MODELS_ROOT], { stdio: 'inherit' });
  fs.unlinkSync(archive);
  return { dir: targetDir, onnxFile: spec.onnxFile };
}

function writePcm16Wav(outPath, floatSamples, sampleRate) {
  const numSamples = floatSamples.length;
  const dataBytes = numSamples * 2;
  const buf = Buffer.alloc(44 + dataBytes);

  buf.write('RIFF', 0);
  buf.writeUInt32LE(36 + dataBytes, 4);
  buf.write('WAVE', 8);
  buf.write('fmt ', 12);
  buf.writeUInt32LE(16, 16);
  buf.writeUInt16LE(1, 20);
  buf.writeUInt16LE(1, 22);
  buf.writeUInt32LE(sampleRate, 24);
  buf.writeUInt32LE(sampleRate * 2, 28);
  buf.writeUInt16LE(2, 32);
  buf.writeUInt16LE(16, 34);
  buf.write('data', 36);
  buf.writeUInt32LE(dataBytes, 40);

  for (let i = 0; i < numSamples; i++) {
    const clamped = Math.max(-1, Math.min(1, floatSamples[i]));
    const int16 = clamped < 0 ? Math.round(clamped * 32768) : Math.round(clamped * 32767);
    buf.writeInt16LE(int16, 44 + i * 2);
  }
  fs.mkdirSync(path.dirname(outPath), { recursive: true });
  fs.writeFileSync(outPath, buf);
}

const jobsPath = process.argv[2];
if (!jobsPath) {
  console.error('Usage: node engine/offline_tts.mjs <jobs.json>');
  process.exit(1);
}

const jobs = JSON.parse(fs.readFileSync(jobsPath, 'utf-8'));
const engines = new Map();

for (const job of jobs) {
  const key = job.voice || 'en_us';
  if (!engines.has(key)) {
    const { dir, onnxFile } = ensureModel(key);
    const tts = new OfflineTts({
      model: {
        vits: {
          model: path.join(dir, onnxFile),
          tokens: path.join(dir, 'tokens.txt'),
          dataDir: path.join(dir, 'espeak-ng-data'),
        },
        numThreads: 2,
        provider: 'cpu',
      },
      maxNumSentences: 1,
    });
    engines.set(key, tts);
  }

  const tts = engines.get(key);
  const speed = typeof job.speed === 'number' ? job.speed : 1.0;
  const audio = tts.generate({ text: job.text, sid: 0, speed });
  writePcm16Wav(job.outWav, audio.samples, audio.sampleRate);
}

console.log(`  ✓ Offline sherpa-onnx synthesized ${jobs.length} clip(s).`);
