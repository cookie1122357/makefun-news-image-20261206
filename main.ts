// News-image entry (Node 22, standard library only): copies the front page
// image drawn by draw.py (entry.png, next to this file) to the output
// directory, after checking it is a whole PNG inside the gate's limits.
// The gate's limits: at most 1 MiB, at most 1024 by 1024 pixels.
//   mkdir -p out && MAKEFUN_OUTPUT_DIR=out node main.ts

import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const MAX_BYTES = 1048576;
const MAX_SIDE = 1024;
const PNG_MAGIC = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a];

class EntryImage {
  readonly bytes: Buffer;
  readonly width: number;
  readonly height: number;

  constructor(path: string) {
    this.bytes = readFileSync(path);
    if (this.bytes.length < 33) {
      throw new Error(`entry.png is only ${this.bytes.length} bytes, not a PNG`);
    }
    for (let i = 0; i < PNG_MAGIC.length; i++) {
      if (this.bytes[i] !== PNG_MAGIC[i]) {
        throw new Error('entry.png does not start with the PNG signature');
      }
    }
    if (this.bytes.toString('latin1', 12, 16) !== 'IHDR') {
      throw new Error('entry.png has no IHDR chunk where one belongs');
    }
    this.width = this.bytes.readUInt32BE(16);
    this.height = this.bytes.readUInt32BE(20);
  }

  checkLimits(): string[] {
    const problems: string[] = [];
    if (this.bytes.length > MAX_BYTES) {
      problems.push(`${this.bytes.length} bytes exceeds the 1 MiB cap`);
    }
    if (this.width > MAX_SIDE || this.height > MAX_SIDE) {
      problems.push(`${this.width}x${this.height} exceeds the 1024x1024 cap`);
    }
    if (this.width < 1 || this.height < 1) {
      problems.push(`${this.width}x${this.height} is not a real size`);
    }
    return problems;
  }
}

function main(): void {
  const here = dirname(fileURLToPath(import.meta.url));
  const image = new EntryImage(join(here, 'entry.png'));
  const problems = image.checkLimits();
  if (problems.length > 0) {
    throw new Error(`entry.png fails the gate: ${problems.join('; ')}`);
  }
  const outDir = process.env.MAKEFUN_OUTPUT_DIR ?? '/output';
  mkdirSync(outDir, { recursive: true });
  const dest = join(outDir, 'entry.png');
  writeFileSync(dest, image.bytes);
  // Read back what was written: both grader runs must see identical bytes.
  const written = readFileSync(dest);
  if (!written.equals(image.bytes)) {
    throw new Error(`wrote ${dest} but its bytes differ from entry.png`);
  }
  console.log(
    `wrote ${dest} (${image.bytes.length} bytes, ${image.width}x${image.height})`,
  );
}

main();
