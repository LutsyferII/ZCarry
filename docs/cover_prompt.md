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

---

## E. i2i по референс-листу предметов (4×4 сетка)

Референс: контактный лист 1024×1024, 4 колонки × 4 ряда, серый фон, две пустые чёрные клетки (ряд 3 и 4, колонка 4). Что на листе:

- ряд 1: T1 латаный мешок с верёвочной лямкой · T2 мешок с фиолетовым кристаллом в горловине · T3 костяной рюкзак с перьями и светлым флаконом · T4 синий чешуйчатый рюкзак с рогом, оранжевым глазом-камнем и фиолетовыми клыками;
- ряд 2: Мутная капля (светло-серая) · Плотная капля (тёмно-янтарная) · T3-I тёмный костяной рюкзак с флаконом · T5 чёрный окованный железом вьюк с большим оранжевым глазом, костяными рёбрами и цепью;
- ряд 3: Капля яда матриарха (зелёная) · Капля мифрильной крови (золотая, расплавленная) · T4-I тёмный рюкзак с круглым медальоном-глазом (зелёный) · пустая клетка;
- ряд 4: Капля миркулитовой скверны (фиолетовая с тёмным сердцем) · Капля адского пламени (красно-оранжевая) · T5-I тёмный шипастый рюкзак с зелёным глазом и тлеющими трещинами · пустая клетка.

Главное при i2i: модель любит тащить в результат саму сетку. Поэтому в промпте явно запрещаем сетку/плитку/серый фон и перечисляем предметы по описанию, а референс подаём как «design reference».

### E1. Основная обложка 16:9 (i2i / image-reference)

```
Using the attached item sheet as the exact design reference, transform it into a single cinematic cover illustration — one real scene, not a grid, not a collage. Keep every item's design, silhouette, materials, colors and glowing details from the reference sheet exactly: the four regular backpacks (patched burlap sack with a rope strap; burlap sack topped with a purple crystal cluster; bone-ribbed khaki haversack with dark feathers and a pale glowing vial; blue dragon-scale backpack with a horn, an orange glowing eye-gem and small purple fangs), the large black iron-bound titan pack with a big orange eye, bone ribs and a chain (T5), the three dark infernal iron packs (blackened bone-and-iron pack with a pale vial; obsidian pack with a round medallion holding a green glowing eye; spiky iron pack with a green eye and glowing ember cracks), and the six glossy teardrop essences (pale silver-grey, dark amber, green venom, molten gold, violet with a dark heart, fiery red-orange). Arrange them on a massive rough wooden table in a torch-lit stone cellar, three-quarter low angle: the five regular backpacks stand in a rising line from smallest to largest (T1 → T5) across the table, while the three infernal packs rise behind them like a dark branching arc, wreathed in embers and red-orange glow. The six essence drops float in the air around the packs like luminous glass droplets with soft bokeh. A huge translucent golden arcane balance scale looms faintly in the shadows behind the table, its runes rising like stairs. Warm torchlight from the left, cool blue-violet magical light from the right, drifting dust and embers, soft contact shadows and reflections on the wood, shallow depth of field, rich saturated colors, painterly Baldur's Gate 3 key-art style, crisp product-like detail on every item, empty dark space in the upper third for a title overlay. Do not reproduce the sheet layout: no grid, no tiles, no grey background, no black cells, no labels, no text, no watermark.
```

**Negative prompt:**

```
grid, contact sheet, sprite sheet, collage, panels, rows and columns, grey backdrop, black empty cells, labels, captions, text, letters, watermark, signature, logo, UI, lowres, blurry, deformed items, melted straps, flat lighting, cartoon, anime, plastic 3d render
```

### E2. Вариант для моделей-редакторов (Flux Kontext, GPT-image, Gemini image): коротко и по делу

```
Turn this item reference sheet into one cinematic 16:9 cover illustration of a dark-fantasy scene. Use the items from the sheet as the exact designs: the four regular backpacks (patched burlap sack, sack with purple crystal, bone-ribbed pack with a pale vial, blue dragon-scale pack with an orange eye-gem) and the large iron-bound pack with the big orange eye stand in a rising row on a heavy wooden table in a torch-lit stone cellar; the three dark infernal iron packs rise behind them in embers and red glow; the six glossy teardrop essences (silver-grey, dark amber, green venom, molten gold, violet with a dark heart, fiery red-orange) float around them like glowing droplets; a faint golden arcane balance scale hangs in the background; warm torchlight from the left, cool blue-violet light from the right; painterly Baldur's Gate 3 key art, crisp detail, empty dark area at the top for a title. Do not keep the grid, the grey background, the empty black cells or any labels.
```

### E3. Альтернативная композиция: «герой и вьюк» (i2i)

```
Using the attached item sheet as the exact design reference, create a single cinematic dark-fantasy illustration (16:9), not a grid. A lone adventurer in worn leather armor and a travel cloak, seen from behind and slightly to the side, stands on a torch-lit cobblestone street at dusk carrying the large black iron-bound titan pack with the big orange eye from the reference sheet, its chains and bone ribs clinking. The three dark infernal iron packs from the sheet rise in a tight ember-lit arc behind the hero like a shadow, while the five regular backpacks (patched burlap sack, purple-crystal sack, bone-ribbed pack with a pale vial, blue dragon-scale pack with an orange eye-gem, and the titan pack itself) are laid out on a wooden handcart beside them, smallest to largest. The six glossy teardrop essences from the sheet (pale silver-grey, dark amber, green venom, molten gold, violet with a dark heart, fiery red-orange) orbit the hero like fireflies with soft bokeh. A faint golden arcane balance scale glows in the twilight sky. Painterly Baldur's Gate 3 key-art style, rich saturated colors, rim light, drifting embers, shallow depth of field, empty dark space at the top for a title. No grid, no tiles, no grey background, no text, no logos, no watermarks.
```

### E4. Квадратная иконка/карточка (i2i, кроп)

```
Using the attached item sheet as the exact design reference, create a single square dark-fantasy card illustration (1:1), not a grid: a close-up hero shot of the large black iron-bound titan pack with the big orange glowing eye, bone ribs and chain from the reference, standing on a rough wooden table in a torch-lit stone cellar, with the blue dragon-scale pack and the spiky ember-lit infernal pack slightly behind it in soft focus. Six glowing teardrop essences (pale silver-grey, dark amber, green venom, molten gold, violet with a dark heart, fiery red-orange) float around it. Warm torchlight from the left, cool blue-violet light from the right, painterly Baldur's Gate 3 key art, crisp detail, dark background with room at the top for a title. No grid, no tiles, no grey background, no labels, no text, no watermark.
```

### Настройки i2i

- **SDXL / SD1.5 / Flux (img2img):** strength (denoise) **0.60–0.75** при 16:9. Ниже 0.5 — сетка и серый фон останутся; выше 0.8 — потеряются детали предметов. CFG 5–7, 30–40 шагов. Референс квадратный: генерируйте сразу в 1344×768 (или 1280×720) и следите, чтобы пропорции не сплющили предметы.
- **IP-Adapter / reference-only / style+object reference (Flux Redux, Midjourney `--sref`/`--cref`/`--oref`):** вес 0.7–0.9, референс — как object/style reference, промпт — сцена из E1. Для моделей с «одной картинкой-референсом» этого достаточно; сетка в результат почти не попадает.
- **Если сетка упорно сохраняется:** сделайте промежуточный коллаж — вырежьте предметы из листа и разложите их в нужной композиции на тёмном фоне в любом редакторе, затем прогоните этот коллаж через img2img на strength **0.45–0.6**. Модель перерисует свет, фон и материалы, сохранив расстановку и узнаваемость.
- **Не перечисляйте в промпте «4×4», «grid», «sheet» без запрета:** любое упоминание сетки без «not a grid / no grid» тянет результат к контактному листу.
