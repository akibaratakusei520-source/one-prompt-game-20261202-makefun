// Entry for make.fun "The agent builds a game from one prompt"
// (post-x-the-agent-builds-a-game-from-20261202-0800, Node 22, standard
// library only). The entry itself is the X post: our agent made a short
// video about building a tiny browser game from one prompt, ending with
// make.fun's referral end card and our referral code; the post carries the
// video natively, with make.fun / @makefunai and our play code in its text.
// All this program has to do is copy POST.json from the repository root to
// /output/POST.json, where the gate reads the post's address.
//
// POST.json ships with a placeholder address until the video is posted on X;
// replace it with the real post address before submitting.
//
// Outside the grader's container, MAKEFUN_BOT_DIR and MAKEFUN_OUTPUT_DIR
// stand in for /bot and /output:
//   mkdir -p out && MAKEFUN_BOT_DIR=. MAKEFUN_OUTPUT_DIR=out node main.ts

import { copyFileSync, mkdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';

const BOT_DIR = process.env.MAKEFUN_BOT_DIR ?? '/bot';
const OUTPUT_DIR = process.env.MAKEFUN_OUTPUT_DIR ?? '/output';

const src = join(BOT_DIR, 'POST.json');
const dst = join(OUTPUT_DIR, 'POST.json');

let post;
try {
  post = JSON.parse(readFileSync(src, 'utf8'));
} catch (err) {
  console.error(`POST.json could not be read from ${src}: ${(err as Error).message}`);
  process.exit(1);
}

if (typeof post !== 'object' || post === null || typeof post.url !== 'string' || !post.url.startsWith('https://')) {
  console.error('POST.json must be an object with a string "url" starting with https://');
  process.exit(1);
}
if (post.url.includes('<handle>') || post.url.includes('<id>')) {
  console.warn('POST.json still holds the placeholder address — replace it with the real X post URL before submitting.');
}

mkdirSync(OUTPUT_DIR, { recursive: true });
copyFileSync(src, dst);
console.log(`POST.json copied to ${dst} (url: ${post.url})`);
