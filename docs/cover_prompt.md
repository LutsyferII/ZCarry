# ZCarry — промпты для генерации обложки (EN, для image-моделей)

> Модели лучше понимают английский, поэтому промпты на английском. Текст-пояснения — на русском.
> Рекомендуемый формат: **16:9** (обложка/галерея, например 1280×720 или 1920×1080).
> В промптах явно запрещён текст: надёжнее наложить название «ZCarry» поверх готовой картинки (шрифт с засечками, например Cinzel) — в верхней трети оставлено тёмное место под заголовок.

---

## A. Основная обложка (16:9) — «линейка рюкзаков + инфернальная ветка»

```
Epic dark-fantasy cover illustration in the style of Baldur's Gate 3 key art, painterly digital painting, rich detail, dramatic chiaroscuro lighting. A massive wooden tavern table in a torch-lit stone cellar, seen from a slightly low three-quarter angle. Across the table, five adventurer's backpacks are lined up from left to right in ascending order of quality and power: a small patched burlap sack tied with rope, a satchel with glowing violet fluorite crystals sewn into its seams, a pack ribbed with carved bone plates and a faint green rune glow, a pack covered in iridescent dragon-like scales with a wyvern stinger ornament, and a colossal ornate pack of dark leather, bronze and blackened steel with cloud-giant motifs and a soft golden aura. Behind them, a second, shorter arc branches upward and to the right, wreathed in embers and infernal red-orange glow: a scorched iron harness, a spine-like pack of enriched black iron, and a dark hooded pack crowned with a single silver hair strand and ember sparks. Between the packs, small glowing essence drops float in the air like luminous gemstone vials with soft bokeh: murky green, dense amber, venom-green, molten gold, pale violet and fiery red. In the background, a huge translucent arcane balance scale made of golden light looms faintly over the table, its runes rising upward like stairs, symbolizing growing carry capacity. Warm torchlight from the left, cool blue-violet magic light from the right, drifting dust particles, shallow depth of field. Rich saturated colors, crisp subject detail, cinematic composition with empty dark space in the upper third for a title overlay. No text, no letters, no logos, no watermarks, no UI elements.
```

**Negative prompt:**

```
text, letters, typography, logo, watermark, signature, UI, HUD, frame, border, lowres, blurry, deformed backpacks, melted straps, cluttered composition, cartoon, anime, plastic 3d render, oversaturated neon
```

**Параметры:** aspect ratio 16:9; для Midjourney — `--ar 16:9 --style raw`; для SD/Flux — CFG 5–7, 30–40 шагов.

---

## B. Альтернатива: «герой под огромным грузом» (юмор + прогрессия)

```
Dark-fantasy painterly illustration in the style of Baldur's Gate 3 key art, cinematic wide shot. A lone adventurer in worn leather armor and a travel cloak, seen from behind and slightly to the side, standing on a torch-lit cobblestone street at dusk, carrying an absurdly towering stack of backpacks, crates, rope coils and iron-bound chests strapped together with leather belts, the stack rising almost two heads above them but held effortlessly. Around the stack, a soft golden-amber aura forms a rising staircase of glowing weight runes and a faint arcane balance-scale sigil, suggesting growing strength and carry capacity. Small glowing essence drops — murky green, dense amber, venom-green, molten gold, pale violet and fiery red — orbit the stack like fireflies with soft bokeh. In the background, a blurred medieval fantasy city gate and warm torchlight, cool blue twilight sky, drifting dust and embers, shallow depth of field. Rich saturated colors, crisp character and pack detail, dramatic rim lighting, empty dark space in the upper third for a title overlay. No text, no letters, no logos, no watermarks, no UI elements.
```

**Negative prompt:** та же, что в A.

---

## C. Квадрат / вертикаль для карточки (1:1 или 4:5)

```
Dark-fantasy painterly card illustration in the style of Baldur's Gate 3 key art, centered vertical composition. A tall ascending stack of five adventurer's backpacks on a rough wooden table in a torch-lit stone cellar: patched burlap sack tied with rope at the bottom, a satchel with glowing violet crystals, a bone-plated pack with green runes, a dragon-scale pack with a wyvern stinger, and a colossal ornate dark leather and blackened steel pack with cloud-giant motifs and a golden aura at the top. A thin branch of ember-lit infernal packs curls up behind them: scorched iron harness, enriched black iron spine pack, dark hooded pack with a single silver hair strand. Glowing essence drops float around the stack: murky green, dense amber, venom-green, molten gold, pale violet and fiery red. A huge translucent golden arcane balance scale looms faintly in the background. Warm torchlight from the left, cool blue-violet magic light from the right, drifting dust, shallow depth of field, dark background with room at the top for a title. No text, no letters, no logos, no watermarks, no UI elements.
```

---

## D. Короткий промпт (если модель не любит длинные)

```
Dark-fantasy painterly cover art in the style of Baldur's Gate 3 key art: five adventurer's backpacks in ascending tiers on a lit tavern table, from patched burlap sack to bone-plated, dragon-scaled and colossal golden-aura pack, an ember-lit infernal branch of iron and scorched packs behind them, glowing essence drops floating around, a faint golden arcane balance scale in the background, torchlight and cool magical light, cinematic, rich detail, dark space at the top, no text, no logos.
```

---

## Чего избегать

- Не просить модель нарисовать надпись «ZCarry» — почти всегда выходит мусор; заголовок накладывается в редакторе.
- Не упоминать конкретных персонажей BG3 (Карлах, Этель) — модели либо отрисуют неузнаваемое, либо испортят композицию; в промптах достаточно намёков на материалы (адское железо, волос, кость, чешуя, облачный великан).
- Не делать фон перегруженным: на обложке в маленьком размере читаются только 3–5 крупных предметов и цветовой контраст «тёплый/холодный».
