# VPN History Shorts — «Как АНБ сломало половину VPN мира»

Вертикальный shorts-ролик 1080×1920, **62.5 сек**, 30 fps, h264/AAC.
Пайплайн полностью на Linux + Python + ffmpeg + sox + edge-tts. Без онлайн-сервисов кроме edge-tts (бесплатный API Microsoft).

Файл: [`vpn_nsa.mp4`](./vpn_nsa.mp4) (~15 МБ).

**v2 (текущая):** добавлен title-card в начале («КАК АНБ СЛОМАЛО ПОЛОВИНУ VPN МИРА»), подложена пользовательская музыка (Dorian Concept — *Hide* slowed+reverbed), голос сделан громче музыки (voice volume 2.0 vs music 0.32 + sidechain ducking ratio=12).

---

## 0. Главный секрет: драматургия, а не графика

Разобрал приёмы [@kisahistory](https://www.youtube.com/@kisahistory/shorts) и других залипающих shorts-каналов. Движок не в том, чтобы показать красивые картинки. Движок в том, чтобы рассказать мини-историю без остановок.

**10 правил которые я выявил и применил для длинного формата (~60 сек):**

1. **Сильный хук в первые 1–2 сек.** Не «в 2013 году…». А **«2013-й. Эдвард Сноуден.»** Имя + год = опорная точка для curiosity gap.

2. **Конфликт-арка длиннее, чем у 15-секундного формата.** Setup → Inciting Incident → Escalation → Twist → Climax → Resolution → Payoff. Каждая ступень в среднем 4–7 сек.

3. **Резка каждые 1.5–3 секунды — никогда дольше.** В 60-секундном ролике это даёт ~25–30 микро-сцен. Если фраза длиннее 3 сек — режь её на 2 capшна.

4. **Цветовая драматургия.** Цвет — это эмоция:
   - **Cyan** (синий лёд) → загадка, факт, итог.
   - **Red** (тревожный) → взлом, опасность, предательство.
   - **Orange** (тёплая угроза) → коррупция стандартов.
   - **Gray** (серый) → смерть, заброшенность.
   - **Green** (зелёный) → спасение, выживание.
   - **Violet** (фиолетовый) → новый герой, революция.
   - **White** (вспышка) → твист, шок.

5. **Конкретика бьёт абстракцию.** «$10 млн», «1024 бит», «4000 строк», «$250 млн в год», «1.5 млн файлов», «2013» — числа лучше слов. Имена («Сноуден», «Доненфельд», «Dual_EC», «BULLRUN», «NIST», «RSA», «IPsec», «OpenVPN», «WireGuard») лучше нарицательных.

6. **Визуальные метафоры, не только типографика.** Бэкдор → жук внутри слова. Подкуп → стрелка с деньгами от АНБ к RSA. Слабый ключ → одинаковые ключи в ряд. PPTP → надгробие с «✝ 2012». OpenVPN → щит с галочкой. WireGuard → молния. Linux → пингвин Tux. Конец интернета свободы → глобус с замками по орбите.

7. **Сабтитры внизу — обязательно.** 85% Shorts смотрят без звука. «Пилюлька» с белым фоном + жирным шрифтом + pop-in анимация (`ease_out_back`). Без них ролик теряет 80% аудитории.

8. **Звуковой нерв.** Каждая склейка — звук:
   - `whoosh` — мягкий переход.
   - `impact` — драматичный приход.
   - `alarm` — опасность.
   - `glitch` — обман/предательство.
   - `ding` — мини-открытие.
   - `pop` — слова-точки («С нуля», «Один»).
   - `sweep_up` — нарастание напряжения.
   - `sub_drop` — смерть, конец.
   Плюс фоновое сердцебиение (`keyclick` пульсация) под напряжёнными секциями.

9. **Эффекты на твистах.** RGB-shift + дрожь камеры в моменты обмана и взлома. Цветная вспышка на смене сцен. Скан-линии и зерно — для аналогового, тревожного флёра.

10. **Кольцевая структура.** Хук «2013-й. Эдвард Сноуден.» закрывается финалом «Один парень слил папку — и переписал интернет.» Замкнули круг — мозг получил closure, ролик кажется законченным произведением.

**Чего не хватает по сравнению с Кисой:** живого иллюстратора-маскота и диктора с интонацией. Это решается ElevenLabs/студией + Midjourney+After Effects. Этот пайплайн даёт **типографические шортс уровня финансово-аналитического Twitter** + полную свободу темы.

---

## 1. Сюжет видео (что внутри)

| # | Время | Сцена | Главное |
|---|---|---|---|
| 0 | 0–2.81 с | **TITLE CARD** (новое в v2) | «VPN HISTORY • EP. 1» → «КАК АНБ СЛОМАЛО ПОЛОВИНУ VPN МИРА» — пунч строка за строкой + красная полоса «CLASSIFIED» внизу. |
| 1 | 2.8–6.8 с | **HOOK** | «2013-й. Эдвард Сноуден.» — силуэт + 1.5 млн файлов в папке. |
| 2 | 6.8–13.9 с | **BULLRUN** | Имя программы, бюджет $250 млн/год, цель — «сломать шифрование». |
| 3 | 13.9–16.4 с | **TWIST** | «Не извне» (зачёркнуто) → «**ИЗНУТРИ**» (slam-in). |
| 4 | 16.4–25.1 с | **PAYOFF: Dual_EC** | АНБ платит RSA $10 млн → Dual_EC становится стандартом NIST → внутри бэкдор (жук на тексте). |
| 5 | 25.1–35.7 с | **IPsec падает** | Корпоративный VPN, 1024-битный Diffie-Hellman — у всех один → АНБ его взломало → VPN превращается в «открытую книгу» под красным глазом. |
| 6 | 35.7–38.3 с | **PPTP RIP** | Надгробие «PPTP ✝ 2012» + MS-CHAPv2 сломан. |
| 7 | 38.3–41.8 с | **OpenVPN устоял** | Зелёный щит с галочкой. Без Dual_EC. |
| 8 | 41.8–48.1 с | **2015 — Доненфельд** | Имя Jason Donenfeld + одинокая фигура за ноутбуком + «**WIREGUARD**» с молнией + «С НУЛЯ. ОДИН.» |
| 9 | 48.1–53.5 с | **Криптография** | ChaCha20 + Curve25519 (визуализация эллиптической кривой) + «4 000 строк» с баром vs OpenSSL ~600k. |
| 10 | 53.5–56.5 с | **Linux Kernel** | Tux + «LINUX KERNEL 5.6» (март 2020). |
| 11 | 56.5–62.5 с | **PAYOFF** | «Ни одного бэкдора», глобус с замками по орбите → «Один парень слил папку — и переписал интернет». |

### Сценарий целиком (`script.txt`)

```
Как АНБ сломало половину VPN мира.
2013-й. Эдвард Сноуден.
Полтора миллиона файлов.
Внутри — программа BULLRUN.
Бюджет — двести пятьдесят миллионов в год.
Цель — сломать шифрование интернета.
Не извне. Изнутри.
АНБ платит RSA десять миллионов.
RSA ставит Dual EC как стандарт.
NIST одобряет.
А внутри — бэкдор АНБ.
Дальше — IPsec, корпоративный VPN.
Все используют один и тот же 1024-битный ключ.
И его АНБ уже взломало.
Половина VPN мира — открытая книга.
PPTP мёртв с 2012-го.
OpenVPN устоял. Без Dual EC.
2015-й. Джейсон Доненфельд.
Пишет WireGuard. С нуля. Один.
ChaCha20. Curve25519. Четыре тысячи строк.
2020 — WireGuard в ядре Linux.
Сегодня бэкдоров в стандартах больше нет.
Один парень слил папку — и переписал интернет.
```

**Все факты проверены:** программа BULLRUN ([NYT/Guardian/ProPublica, 5 сент 2013](https://www.propublica.org/article/the-nsas-secret-campaign-to-crack-undermine-internet-encryption)), $10 млн RSA ([Reuters, 20 дек 2013](https://www.reuters.com/article/2013/12/20/us-usa-security-rsa-idUSBRE9BJ1C220131220)), Logjam IPsec ([Wouters, май 2015](https://nohats.ca/wordpress/blog/2015/05/20/weakdh-and-ike-ipsec/)), MS-CHAPv2 сломан ([Marlinspike, июль 2012](https://www.cloudcracker.com/blog/2012/07/29/cracking-ms-chap-v2/)), WireGuard < 4000 строк ([Donenfeld NDSS-2017 paper](https://www.wireguard.com/papers/wireguard.pdf)), Linux 5.6 (март 2020).

---

## 2. Что понадобится

### Софт
| Инструмент | Зачем | Установка |
|---|---|---|
| `ffmpeg` | склейка кадров, аудиомикс, кодирование mp4 | `sudo apt install ffmpeg` |
| `sox` | синтез SFX (whoosh, alarm, glitch, sub_drop, …) | `sudo apt install sox libsox-fmt-all` |
| Python 3.10+ | рендер кадров | системный |
| `Pillow` (PIL) | рисование кадров | `pip install Pillow` |
| `edge-tts` | бесплатный нейросетевой TTS Microsoft | `pip install edge-tts` |

### Шрифты
Любые жирные display-шрифты с поддержкой кириллицы. В этом ролике — **Montserrat** (Black, ExtraBold, Bold):
```bash
mkdir -p fonts && cd fonts
curl -sLo Montserrat-Black.ttf     "https://github.com/JulietaUla/Montserrat/raw/master/fonts/ttf/Montserrat-Black.ttf"
curl -sLo Montserrat-ExtraBold.ttf "https://github.com/JulietaUla/Montserrat/raw/master/fonts/ttf/Montserrat-ExtraBold.ttf"
curl -sLo Montserrat-Bold.ttf      "https://github.com/JulietaUla/Montserrat/raw/master/fonts/ttf/Montserrat-Bold.ttf"
```

### Музыка
**v2 (текущая):** подложена пользовательская музыка — **Dorian Concept — *Hide* (Slowed x Reverbed)**. Обрезается до 63 сек, ресамплится в 48 kHz mono, добавляется fade in/out — это делает одно-разовый `ffmpeg` вызов в пиайплайне (см. ниже). Громкость коробки 0.32 (против голоса 2.0) + sidechain ducking под голосом — музыка явно тише диктора.

**v1 (история):** синтезированный dark cinematic bed (`build_music.py`, sub-bass + minor-triad pad + heartbeat-kick). Скрипт остаётся в репо и может быть возвращён (лицензия чистая, без внешних треков).

---

## 3. Пайплайн целиком

```
[ script.txt ] ──> edge-tts ──> voice.mp3 ──> atempo=1.13 ──> voice_final.mp3
                                                      \
[ render.py ] ──> frames/*.png ───────────────────────> ffmpeg ──> vpn_nsa.mp4
                                                      /
[ build_music.py ] ──> bg_music.wav                  /
[ build_audio.py ] ──> sfx/fx.wav  +  voice_final.mp3
                ──> audio_final.m4a (sidechain ducking + loudnorm)
```

5 стадий:
1. **Сценарий** — текст `script.txt` (~100 слов, начинается с тайтла «Как АНБ сломало половину VPN мира»).
2. **TTS** — `edge-tts ru-RU-DmitryNeural --rate=+25%`, потом `atempo=1.13` чтобы дотянуть до **61.99 сек**.
3. **Кадры** — Python + PIL, 30 fps × 62.5 с = **1875 кадров** (parallelism через `multiprocessing.Pool`).
4. **Аудио** — голос (volume 2.0) + пользовательская музыка (volume 0.32 + sidechain ducking) + 28 SFX-пинов на склейках.
5. **Финал** — `ffmpeg` склеивает PNG-секвенцию с аудио в mp4.

---

## 4. Озвучка через edge-tts

```bash
edge-tts \
  --voice ru-RU-DmitryNeural \
  --rate=+25% \
  --text "$(cat script.txt)" \
  --write-media voice.mp3 \
  --write-subtitles voice.vtt
```

Получили **~67 сек** — слишком длинно для shorts (хочется ≤60 сек). Применяем `atempo` чтобы ускорить без изменения тона:

```bash
ffmpeg -y -i voice.mp3 -filter:a "atempo=1.13" voice_final.mp3
# 61.99 сек.
```

`voice.vtt` нужен только как справочник: тайминги фраз делим на 1.13 — и подставляем в массив `SUBTITLES` в `render.py`.

> **Если хотите голос лучше:** замените `edge-tts` на ElevenLabs / OpenAI TTS. edge-tts всё равно слышно как нейронку; для рекламы — живой диктор.

---

## 5. Рендер кадров (`render.py`)

### Структура

```python
W, H = 1080, 1920
FPS = 30
DURATION = 62.5
TOTAL_FRAMES = int(DURATION * FPS)  # 1875

SCENES = [
    (0.00,   2.81, scene_title,     ACCENT_CYAN,   BG_DEEP),    # NEW in v2
    (2.81,   6.79, scene_snowden,   ACCENT_CYAN,   BG_DEEP),
    (6.79,  13.94, scene_bullrun,   ACCENT_RED,    BG_DARK_RED),
    (13.94, 16.39, scene_inside,    ACCENT_RED,    BG_DARK_RED),
    (16.39, 25.06, scene_rsa_deal,  ACCENT_ORANGE, BG_DARK_RED),
    (25.06, 35.71, scene_ipsec,     ACCENT_ORANGE, BG_DARK_RED),
    (35.71, 38.26, scene_pptp,      ACCENT_GRAY,   BG_DARK),
    (38.26, 41.75, scene_openvpn,   ACCENT_GREEN,  BG_DARK_GREEN),
    (41.75, 48.12, scene_donenfeld, ACCENT_VIOLET, BG_DARK_VIOLET),
    (48.12, 53.48, scene_crypto,    ACCENT_CYAN,   BG_DARK_VIOLET),
    (53.48, 56.47, scene_linux,     ACCENT_CYAN,   BG_DEEP),
    (56.47, 63.00, scene_payoff,    ACCENT_CYAN,   BG_DEEP),
]
```

### Ключевые приёмы

#### Easing-функции
```python
def ease_out_cubic(t):  return 1 - (1 - t) ** 3
def ease_out_back(t, s=1.7):
    t -= 1
    return 1 + t * t * ((s + 1) * t + s)
def ease_in_out(t): return 0.5 - 0.5 * math.cos(math.pi * t)
```
Используем `ease_out_back` для слов-«пуш-инов» (overshoot даёт ощущение веса).

#### Текст всегда вписывается в ширину
```python
def sized_font(path, text, target_size, max_w):
    # бинпоиск самого большого размера, при котором текст ≤ max_w
```

#### Иконки — нарисованы примитивами PIL
| Иконка | Функция | Применение |
|---|---|---|
| Щит + чек | `shield_icon` | OpenVPN «устоял» |
| Замок (целый/сломанный/открытый) | `lock_icon` | глобус-сцена payoff + сцена BULLRUN |
| Папка с вылетающими бумагами | `folder_icon` | Сноуден сливает 1.5 млн файлов |
| Денежная монета | `money_icon` | $250M орбита |
| Жук с лапками и антеннами | `bug_icon` | «бэкдор внутри Dual_EC» |
| Человек (силуэт) | `person_icon` | Сноуден, Доненфельд |
| Ноутбук | `laptop_icon` | Доненфельд за работой |
| Эллипс-глаз с красным зрачком | `eye_icon` | «открытая книга» VPN под наблюдением |
| Шестиугольный бейдж | `hex_badge` | NSA эмблема |
| Печать APPROVED | `stamp_icon` | NIST одобряет Dual_EC |
| Ключ (голова + ствол + зубцы) | `key_icon` | «1024-битный ключ у всех» |
| Открытая книга (две страницы) | `open_book` | «VPN — открытая книга» |
| Пингвин Tux | `tux_icon` | Linux kernel 5.6 |
| Молния (Z-образный многоугольник) | inline | WireGuard logo |
| Надгробие | inline | PPTP ✝ 2012 |
| Эллиптическая кривая | inline | визуализация Curve25519 |

#### Сабтитры «пилюлькой»
```python
SUBTITLES = [
    (0.09, 2.56,  "2013 • ЭДВАРД СНОУДЕН"),
    (2.51, 4.18,  "1.5 МЛН ФАЙЛОВ"),
    (4.18, 6.18,  "ПРОГРАММА BULLRUN"),
    (6.18, 8.82,  "$250 МЛН В ГОД"),
    # ... всего 28 блоков
    (56.35, 59.45, "ПЕРЕПИСАЛ ИНТЕРНЕТ"),
]
```
Pop-in с `ease_out_back`, padding `(36, 22)`, shadow с GaussianBlur(8).

#### Glitch / RGB-shift / Flash
Драматические сцены (взлом, обман) усилены RGB-shift'ом и color-flash'ами:

```python
GLITCH_ZONES = [
    (6.0, 6.4, 1.0),     # whoosh into BULLRUN reveal
    (13.6, 14.0, 1.0),   # "ИЗНУТРИ" slam
    (20.0, 20.4, 1.0),   # bug reveal — бэкдор внутри Dual_EC
    (28.2, 28.6, 1.0),   # "АНБ ВЗЛОМАЛО"
    (30.3, 30.7, 0.8),   # VPN = open book
    (33.0, 33.3, 0.7),   # transition to PPTP
]

FLASH_ZONES = [
    (4.10, 4.30, ACCENT_RED, 0.7),     # → BULLRUN
    (11.30, 11.48, ACCENT_RED, 0.6),   # → twist
    (13.70, 13.95, (255,255,255), 0.55), # → ИЗНУТРИ
    # ... 9 вспышек на склейках
]
```

#### HUD
Верхний левый угол: бейдж канала `NSA • VPN HISTORY`. Верхний правый: таймкод `00:NN` с пульсирующей красной точкой REC. Снизу: прогресс-бар.

#### Параллельный рендер
```python
from multiprocessing import Pool, cpu_count
with Pool(cpu_count() - 1) as pool:
    pool.map(_render_one, range(TOTAL_FRAMES))
```
На 8-ядерном VM 1875 кадров рендерятся за ~5 минут.

---

## 6. Звуковое оформление

### 6.1 SFX через `sox`

Все эффекты — synth на лету, никакие сэмплы качать не нужно:

```bash
# Whoosh — розовый шум + полосовая фильтрация + затухание + reverb
sox -n -r 48000 sfx/whoosh.wav synth 0.40 pinknoise vol 0.85 \
  highpass 200 lowpass 4000 fade 0.02 0.40 0.25 reverb 25

# Alarm — sawtooth с тремоло (опасность)
sox -n -r 48000 sfx/alarm.wav synth 0.6 sawtooth 220:330 channels 1 \
  vol 0.6 fade 0.02 0.6 0.2 tremolo 8 60

# Glitch — узкополосный шум + echo (плохой сигнал)
sox -n -r 48000 sfx/glitch.wav synth 0.18 whitenoise vol 0.7 \
  lowpass 1800 fade 0.005 0.18 0.05 echo 0.8 0.6 60 0.4

# Sub-drop — суб-бас падение (смерть PPTP)
sox -n -r 48000 sfx/sub_drop.wav synth 1.0 sine 100-40 vol 0.85 \
  fade 0.005 1.0 0.8

# Sweep-up — нарастание напряжения
sox -n -r 48000 sfx/sweep_up.wav synth 0.5 sine 200-2000 vol 0.4 \
  fade 0.01 0.5 0.3

# Impact, ding, pop, typewriter, keyclick — см. build_audio.py
```

### 6.2 Раскладка SFX по таймлайну (`build_audio.py`)

27 SFX-пинов привязаны к склейкам сцен:

```python
SCENE_CUTS = [
    (0.0,   "impact"),    # Snowden hook
    (4.18,  "whoosh"),    # BULLRUN
    (6.20,  "glitch"),    # BULLRUN glitch на reveal
    (8.82,  "sweep_up"),  # $250M
    (11.33, "whoosh"),    # НЕ ИЗВНЕ
    (12.57, "whoosh"),    # ИЗНУТРИ
    (13.78, "alarm"),     # АНБ → RSA
    (16.28, "ding"),      # Dual_EC = СТАНДАРТ
    (18.78, "ding"),      # NIST одобрил
    (20.32, "glitch"),    # внутри — бэкдор
    (22.45, "whoosh"),    # IPsec
    (25.28, "sweep_up"),  # 1024-битный ключ
    (28.39, "alarm"),     # АНБ взломало
    (30.52, "glitch"),    # VPN = открытая книга
    (33.10, "sub_drop"),  # PPTP RIP
    (35.65, "whoosh"),    # OpenVPN устоял
    (37.41, "ding"),      # Без Dual_EC
    (39.14, "whoosh"),    # 2015 Доненфельд
    (41.66, "pop"),       # WireGuard
    (43.27, "pop"),       # С нуля
    (44.41, "pop"),       # Один
    (45.50, "ding"),      # ChaCha20
    (46.89, "ding"),      # Curve25519
    (49.20, "impact"),    # 4000 строк
    (50.87, "whoosh"),    # WireGuard в ядре Linux
    (53.86, "sweep_up"),  # бэкдоров больше нет
    (56.35, "impact"),    # переписал интернет
]
```

Плюс **сердцебиение** — тихий `keyclick` каждые 1.333 сек между 4–33 с (тревожные секции).

### 6.3 Финальный микс с дакингом музыки под голос

Ключ к «профессиональному» звуку — **sidechain compression**: фоновая музыка автоматически тише, когда говорит диктор.

```bash
ffmpeg -y \
  -i voice_final.mp3 -i bg_music.wav -i sfx/fx.wav \
  -filter_complex "\
[0:a]aresample=48000,pan=mono|c0=c0,apad,atrim=0:62.5,volume=2.0[v]; \
[1:a]aresample=48000,pan=mono|c0=c0,atrim=0:62.5,\
     afade=t=in:st=0:d=0.4,afade=t=out:st=61.0:d=1.4,volume=0.32[m_raw]; \
[v]asplit=2[vmain][vsc]; \
[m_raw][vsc]sidechaincompress=threshold=0.035:ratio=12:attack=15:release=320:makeup=1[m_duck]; \
[2:a]aresample=48000,pan=mono|c0=c0,atrim=0:62.5,volume=0.6[f]; \
[vmain][m_duck][f]amix=inputs=3:duration=longest:normalize=0,atrim=0:62.5[mix]; \
[mix]loudnorm=I=-14:LRA=11:TP=-1.5[out]" \
  -map "[out]" -c:a aac -b:a 192k audio_final.m4a
```

Что тут происходит:
1. **`voice`** — `volume=1.7`, голос доминирует.
2. **`music`** — `volume=0.45` + fade in/out.
3. **`asplit`** — копия голоса как **управляющий сигнал** для компрессора.
4. **`sidechaincompress`** — когда голос громко, музыка автоматически приглушается (`ratio=10`, `attack=20мс`, `release=350мс`).
5. **`fx`** — SFX-дорожка, `volume=0.65`, поверх музыки.
6. **`amix`** — финальный микс.
7. **`loudnorm`** — приводим к стандарту YouTube/Instagram **−14 LUFS**.

### 6.4 Музыкальная подложка (v2 — внешний файл)

В текущей версии музыка — это пользовательский mp3-файл (Dorian Concept — *Hide* slowed+reverbed). Обработка одним вызовом `ffmpeg`:

```bash
ffmpeg -y -ss 0 -t 70 -i "<path>/Dorian_Concept_-_Hide_Slowed_x_Reverbed.mp3" \
  -ac 1 -ar 48000 \
  -af "volume=1.0,afade=t=in:st=0:d=0.6,afade=t=out:st=61:d=1.4,atrim=0:63" \
  -c:a pcm_s16le bg_music.wav
```

Для предыдущей версии был синтезированный бэк (скрипт `build_music.py` остаётся в репо):

Полностью синтезированная в sox:
- **Sub-bass drone** A1 (~55 Hz) с медленным тремоло.
- **Minor-triad pad**: A2 + C3 + E3 с reverb 35.
- **Heartbeat-kick** каждые 1.333 сек (90 BPM, каждые 2 ноты), louder каждый 4-й удар.
- **Dark wind** — отфильтрованный pink noise с медленным тремоло.
- **Alarm-pulse** 0.4 сек на старте + **glitch-stutter** на 14-й и 30-й секундах (для напряжённых секций).

Получаем 60-секундный мрачный кинематографический трек — идеально под тему «АНБ ломает шифрование».

---

## 7. Финальная склейка

```bash
ffmpeg -y -framerate 30 -i frames/frame_%05d.png \
  -i audio_final.m4a \
  -c:v libx264 -pix_fmt yuv420p -preset medium -crf 19 \
  -c:a aac -b:a 192k -shortest \
  -movflags +faststart \
  vpn_nsa.mp4
```

Параметры:
- `-crf 19` — высокое качество.
- `-pix_fmt yuv420p` — обязательно для QuickTime/Instagram.
- `-movflags +faststart` — moov-атом в начале, мгновенный старт стрима.
- `-shortest` — обрезать по самой короткой дорожке.

Результат: **1080×1920, 62.5 сек, h264/AAC, ~15 МБ**.

---

## 8. Структура проекта

```
yaxscjqb/
├── README.md                  # этот файл
├── script.txt                 # текст озвучки
├── voice_final.mp3            # TTS-озвучка (61.99 с после atempo=1.13)
├── audio_final.m4a            # финальный микс voice + music (ducked) + fx
├── vpn_nsa.mp4             # 🎬 готовый shorts
├── thumbnail.png              # превью-кадр (title card)
├── fonts/
│   ├── Montserrat-Black.ttf
│   ├── Montserrat-ExtraBold.ttf
│   └── Montserrat-Bold.ttf
├── sfx/                       # все звуковые эффекты + собранная fx.wav
│   ├── whoosh.wav, impact.wav, pop.wav, ding.wav
│   ├── alarm.wav, glitch.wav, sub_drop.wav, sweep_up.wav
│   ├── typewriter.wav, keyclick.wav
│   └── fx.wav                 # собранная SFX-дорожка
├── render.py                  # рендер 1875 кадров (12 сцен × 29 капшнов)
├── build_music.py             # синтез dark cinematic bed (60 с)
├── build_audio.py             # SFX timeline + sidechain mix
└── .gitignore                 # frames/, preview/, voice.mp3, _music_tmp/, bg_music.wav
```

### Версии и что менялось

| Версия | Тема | Длит. | Сцены | Что добавлено |
|---|---|---|---|---|
| v1 | Как АНБ сломало половину VPN мира | 59.5 с | 11 сцен / 28 капшнов / 27 SFX | Длинный формат, синтезированный dark cinematic bed, sub-drop на смерти PPTP, баровое сравнение 4000 vs 600000 строк, эллиптическая кривая для Curve25519, пингвин Tux, надгробие |
| **v2 (текущая)** | Та же | **62.5 с** | **12 сцен / 29 капшнов / 28 SFX** | **Title-card в начале** («VPN HISTORY • EP. 1 / КАК АНБ СЛОМАЛО ПОЛОВИНУ VPN МИРА» + красная «CLASSIFIED»-полоса). **Пользовательская музыка** (Dorian Concept — *Hide* slowed+reverbed) вместо синтезированной. **Громкий голос** (volume 2.0 vs music 0.32) + sidechain ducking ratio=12. |

---

## 9. Как переделать под другую тему

### По стилю
| Параметр | Где менять | Эффект |
|---|---|---|
| Палитра | `ACCENT_*` в `render.py` | смена настроения |
| Шрифт | `F_BLACK`, `F_XBOLD`, `F_BOLD` | характер бренда |
| Длительность | `DURATION`, `atempo` в TTS | 15 / 30 / 60 сек |
| Плотность | паузы между сценами в `SCENES` | плотный поток vs дыхание |

### По теме (5 минут чтобы заменить весь ролик)

1. Замените `script.txt` на новый текст.
2. Пересгенерируйте `voice.mp3` через edge-tts, прогоните через `atempo` чтобы дотянуть до целевой длительности.
3. По таймингам из `.vtt` обновите массивы `SCENES` и `SUBTITLES` в `render.py` (поделив всё на коэффициент `atempo`).
4. Подберите акцентные цвета и иконки. Большинство уже есть готовые в `render.py`.
5. Обновите `SCENE_CUTS` в `build_audio.py` — SFX-пины на новые моменты.
6. `python3 render.py && python3 build_audio.py && ffmpeg ...`

### Идеи для следующих роликов (VPN-тематика)
- **«Кто читает твой трафик прямо сейчас»** — путь пакета: провайдер → магистраль → Room 641A → Сноуден → ECHELON.
- **«Великий Китайский Файрвол vs VPN — 25 лет войны»** — Golden Shield → DPI → Shadowsocks (clowwindy) → V2Ray → Trojan → obfs.
- **«Tor — как ВМФ США случайно создал даркнет»** — 1995, NRL → опенсорс → Silk Road → Ulbricht.
- **«Бесплатный VPN — это ты товар»** — Hola → SuperVPN → Facebook Onavo → китайские VPN.

Структура одна: имя/факт → конфликт → твист → решение → итог. Меняется только содержание сцен и иконки.

---

## 10. Что **не** делается этим пайплайном

- Нет рисованных персонажей-маскотов (как кот у Кисы). Нужен иллюстратор + Midjourney/SDXL + After Effects/Rive.
- Нет покадровой 2D-мультипликации.
- TTS звучит как нейронка, не как живой диктор. Для коммерческого — ElevenLabs / Play.ht / запись в студии.
- Нет автоматического lip-sync под персонажа.
- Нет 3D-сцен (для 3D — Blender + Eevee + Python-API).

Для «Кисы»-уровня нужен дизайнер + аниматор + диктор. Этот пайплайн даёт **типографические shorts** в духе финансово-аналитического Twitter / cyberpunk-инфографики — другой жанр, но в 100 раз быстрее и без лицензионных проблем.

---

## 11. Полезные команды

```bash
# проверить длительность аудио/видео
ffprobe -i file.mp4 2>&1 | grep Duration

# вытащить кадр на проверку
ffmpeg -ss 7.0 -i vpn_nsa.mp4 -frames:v 1 check.png

# проверить громкость
ffmpeg -i vpn_nsa.mp4 -af volumedetect -f null /dev/null 2>&1 | grep volume

# ускорить/замедлить аудио без изменения тона
ffmpeg -i voice.mp3 -filter:a "atempo=1.13" voice_final.mp3

# пережать под лимит размера для Instagram (макс ~100 МБ)
ffmpeg -i vpn_nsa.mp4 -c:v libx264 -crf 25 -preset slow compressed.mp4
```

---

## 12. Воспроизводимый запуск

```bash
# 1. Установить инструменты
sudo apt install -y ffmpeg sox libsox-fmt-all
pip install Pillow edge-tts

# 2. Скачать шрифты (см. раздел 2.2)
# 3. TTS
edge-tts --voice ru-RU-DmitryNeural --rate=+25% \
  --text "$(cat script.txt)" --write-media voice.mp3 --write-subtitles voice.vtt
ffmpeg -y -i voice.mp3 -filter:a "atempo=1.13" voice_final.mp3

# 4. Музыка v2 — обработать пользовательский mp3
ffmpeg -y -ss 0 -t 70 -i "<path>/Dorian_Concept_-_Hide_Slowed_x_Reverbed.mp3" \
  -ac 1 -ar 48000 \
  -af "volume=1.0,afade=t=in:st=0:d=0.6,afade=t=out:st=61:d=1.4,atrim=0:63" \
  -c:a pcm_s16le bg_music.wav

# (или v1 fallback: python3 build_music.py)

# 5. Рендер 1875 кадров (~5 мин на 8 ядрах)
python3 render.py

# 6. SFX + микс
python3 build_audio.py

# 7. Финальный mp4
ffmpeg -y -framerate 30 -i frames/frame_%05d.png -i audio_final.m4a \
  -c:v libx264 -pix_fmt yuv420p -preset medium -crf 19 \
  -c:a aac -b:a 192k -shortest -movflags +faststart vpn_nsa.mp4
```

---

## 13. Лицензия

- Код (`render.py`, `build_*.py`) — пишите как угодно.
- Шрифты Montserrat — OFL, можно коммерчески.
- Edge-TTS — Microsoft Cognitive Services, для личного/демо использования бесплатно. Для коммерции — проверьте ToS.
- Музыка — полностью синтезирована sox/ffmpeg, лицензия чистая.
- Все SFX — синтезированы sox, лицензия чистая.

Удачи. Если что-то не получается — пайплайн модульный, можно отлаживать каждую стадию отдельно: проверьте сначала длительность голоса, потом 5 превью-кадров, потом аудиомикс через наушники, и только потом финальную склейку.
