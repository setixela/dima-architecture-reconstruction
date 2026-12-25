# Двор вечером — 3D-реконструкция

Сцена восстановлена по одному короткому ночному видео: деревянный навес с решёткой «ёлочкой», пергола с качелями, плиточная рамка фонтана, мощение, фасады с витринами, гирлянды, ёлка и дальний план.

**Открыть в браузере:** https://setixela.github.io/dima-architecture-reconstruction/

Это настоящая 3D-сцена, а не видео и не слайды. Кадров исходного видео и вырезанных из них текстур здесь нет: вся геометрия построена кодом, материалы процедурные.

![Навес и ёлка](renders/2-canopy.png)

## Что внутри

| Путь | Что это |
|---|---|
| `blender/dima_courtyard.blend` | редактируемая сцена Blender 5.2, коллекции, UV, PBR, текстуры упакованы |
| `blender/build_scene.py`, `build_city.py`, `lib.py` | построитель сцены |
| `blender/textures.py`, `textures/` | процедурные PBR-текстуры |
| `blender/web_prepare.py`, `bake.py`, `export_glb.py` | подготовка веб-версии: объединение, карты света, экспорт |
| `web/public/assets/courtyard.glb` | сжатая модель для сайта (WebP + meshopt) |
| `web/` | сайт на Three.js, сборка Vite |
| `renders/` | три итоговых кадра 2560×1440: `1-overview.png`, `2-canopy.png`, `3-closeup.png` |
| `docs/measurements.md` | как снят размер, что предположено, чего в видео не видно |

## Управление

- мышь или палец — вращение, колесо или щипок — приближение, правая кнопка — сдвиг;
- `1`, `2`, `3` — сохранённые виды: общий, навес, крупный план;
- «Прогулка» — `WASD` или стрелки, `Shift` ускоряет; на телефоне джойстик;
- «Как в видео» — поворот из точки съёмки.

## Свет

Рассеянный свет и мягкие тени запечены в Cycles и лежат в картах света. Блики от ламп, отражения на мощении и ореолы считаются в браузере. Поэтому тени неподвижны: если передвинуть объект в .blend, карты нужно запечь заново.

## Собрать заново

Нужны Blender 5.2, Python 3 с `numpy`, `opencv-python`, `Pillow` и Node.js 20+.

```sh
python3 blender/textures.py
blender -b --factory-startup -P blender/build_scene.py -- blender/dima_courtyard.blend
blender -b blender/dima_courtyard.blend --factory-startup -P blender/web_prepare.py -- _work/web.blend
blender -b _work/web.blend --factory-startup -P blender/bake.py -- _work/lm 48 F0 F4 F6 F7 F8 F10 F11 Gv Gl ENV G
blender -b _work/web.blend --factory-startup -P blender/bake.py -- _work/lm 24 S
python3 tools/lightmaps.py _work/lm web/public/assets
blender -b _work/web.blend --factory-startup -P blender/export_glb.py -- _work/raw.glb
cd web && npm ci
node optimize.mjs ../_work/raw.glb ../_work/raw.materials.json public/assets/courtyard.glb
npm run build
```

## Цифры

- .blend: 884 объекта, 2,25 млн треугольников, 65 599 камней мощения отдельной геометрией, 40 упакованных текстур.
- Веб-модель: 1,73 млн треугольников, 32 МБ. Ветви и хвоя прорежены примерно до 57 %, остальная геометрия та же.
- На MacBook с M1 Pro в Chrome при проверке было 41–58 кадров/с; когда процессор и видеокарту занимали другие программы, частота падала до 8–14. Если устройство не успевает, сайт сам снижает разрешение, а затем отключает отражения.
- `courtyard.glb` сжат meshopt, текстуры в WebP. Он открывается в Three.js и Blender 5.2; программы без поддержки этих расширений его не прочтут. Для редактирования берите .blend: там отдельные объекты и коллекции.

## Точность

Камера в видео только поворачивается, поэтому масштаб и глубина выведены из калибровки и предполагаемой высоты съёмки 1,56 м. Ближний план восстановлен по видимым деталям, дальний — по силуэту и ритму окон. Полный список допущений — в [docs/measurements.md](docs/measurements.md).
