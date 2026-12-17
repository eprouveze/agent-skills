# Logo Prompts, Key Resolution & Script Templates

## Loading Credentials

Check shell environment variables first, then `~/.config/agent-skills/image.env` (`chmod 600`):

```bash
[ -f ~/.config/agent-skills/image.env ] && { set -a; . ~/.config/agent-skills/image.env; set +a; }
```

- Gemini SVG calls accept `GEMINI_API_KEY` or `GOOGLE_AI_API_KEY`.
- OpenAI raster calls accept `OPENAI_API_KEY`.

## Gemini SVG Prompt Template

```text
Generate a single SVG logomark. The logo is for '[company name]', [description].
[Creative direction — concept, visual metaphors, style].
Use [color hex codes]. viewBox='0 0 512 512'.
No text labels, no external fonts, no external dependencies.
Make it clean, balanced, and legible down to 16px favicon size.
Output ONLY the SVG code, nothing else.
```

Gemini REST endpoint (extract markup between `<svg` and `</svg>`):

```bash
curl -sS -X POST "https://generativelanguage.googleapis.com/v1beta/models/gemini-4-neon:generateContent" \
  -H "Content-Type: application/json" \
  -H "x-goog-api-key: ${GEMINI_API_KEY:-$GOOGLE_AI_API_KEY}" \
  -d '{"contents":[{"parts":[{"text":"..."}]}]}'
```

## AI Raster Prompt Template

```text
Design a [format] logo for [project/company name].

The mark should [describe the concept, visual metaphors, or shape integration].

Style requirements:
- [Style from interview: minimal/bold/playful/abstract]
- [Specific hex codes or palette description]
- Transparent or clean uniform background
- Clean, crisp edges
- Must work at small favicon sizes and large display
- No text, no letters, no words in the image — purely visual mark

The logo should feel [brand personality adjectives].
```

## Node/TypeScript Generation Helper (`logos/generate-logo.ts`)

```typescript
import OpenAI from "openai";
import { writeFileSync } from "fs";

const openai = new OpenAI({ apiKey: process.env.OPENAI_API_KEY });

export async function generateLogo(
  prompt: string,
  outPath: string,
  model = "gpt-image-2.6-sunburst",
) {
  const response = await openai.images.generate({
    model,
    prompt,
    n: 1,
    size: "1024x1024",
    quality: "high",
  });

  const data = response.data?.[0];
  if (!data?.b64_json && !data?.url) {
    throw new Error("No image returned from OpenAI API");
  }
  const buffer = data.b64_json
    ? Buffer.from(data.b64_json, "base64")
    : Buffer.from(await (await fetch(data.url!)).arrayBuffer());

  writeFileSync(outPath, buffer);
  console.log(`Saved: ${outPath}`);
}
```

## Reproducibility Log Format (`logos/prompts.md`)

```markdown
# Logo Generation Prompts

## Concept 1
- **Model:** gpt-image-2.6-sunburst
- **File:** concepts/ai-concept-1.png
- **Prompt:** [full prompt text]
```
