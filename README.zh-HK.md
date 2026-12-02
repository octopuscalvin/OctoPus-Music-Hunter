# OctoPus Music Hunter

一 click 開嘅遊戲／BEMANI 音樂整理器同播放器。揀一個專輯 folder，佢會讀晒入面所有 track 嘅 tag、封面同 txt 筆記；撳 **Hunt the wikis** 就會上網搵正確資料，畀你逐格 review 先寫入。

[English README](README.md)

## 用法

1. 開 `dist\OctoPus Music Hunter.exe`（唔使裝 Python）。
2. **Open folder**、貼 path 入上面條 bar，或者直接將 folder 拖入窗口。最近開過嘅 folder 會記住。
3. 檢查 Album／Artist 搜尋字（預設由 tag 或者 folder 名 `Artist~~Album` 拆出嚟），撳 **Hunt the wikis**。
4. 右邊 **Matches** 會按「tracklist 同你啲檔案有幾夾」排分，最高分嗰個自動揀咗。可以撳其他版本（例如 Re Edition）比較。
5. 表入面粉紅色格 = 會改，下面刪除線係舊值。
   - 上面 chips 揀邊啲欄位要套用（Genre／Composer／Comment 預設唔剔）。
   - 每行 checkbox 揀邊首歌要改；配對唔到嘅檔案預設唔剔。
   - 雙擊任何格可以手動改（Tab 跳下一格，Esc 取消）。
6. 封面：如果 wiki 封面比你現有嘅大，會預設剔「Embed in tracks」同「Save cover.jpg」（舊 cover.jpg 會改名做 `cover (old).jpg`）。
7. 撳 **Save**，再撳一次確認，先會真係寫入檔案。

快捷鍵：`Ctrl+O` 開 folder、`Ctrl+S` 儲存、`Ctrl+E` 開關 Manual Update、`F5` 重新讀取。

### 檔案名補資料（唔使上網）

一開 folder 就會檢查：冇 title 嘅歌用檔案名做 title（`01-Vivid Theory.aiff` → `Vivid Theory`），冇 track number 就用檔案名前面個數字，MP3 被截斷做 30 字嘅 title 都會用檔案名補返。全部係粉紅格建議，要撳 Save 先會寫入。之後 Hunt 到 wiki，wiki 配對唔到嘅歌仍然會保留呢啲檔案名建議。

### Manual Update（Save 隔離個掣）

打開之後個表變成試算表：
- Click／拖 = 揀格；Shift-click = 揀一個範圍；Ctrl-click = 加／減一格；click 欄位標題 = 揀成欄。
- 直接打字、Enter 或 F2 = 改；揀咗幾格再改 = 一次過全部改晒。
- `Ctrl+A`（再按一次 = 全表）、`Ctrl+C`、`Ctrl+V`（一個值 → 填晒所有揀咗嘅格；多行 → 由上而下填；Excel 複製嘅表格 → 由左上角貼落去）、`Del` 清空、`Ctrl+Z` 還原、方向鍵移動。
- 揀咗格會出 batch bar：同一值、Find → Replace、Title from file name、Number 1…n（Track 欄）、Clear、Undo。

## 資料來源（順序）

| 次序 | 來源 | 用途 |
|---|---|---|
| 1 | RemyWiki（API） | 專輯頁：名、artist、發售日、型號、label、封面、每碟 tracklist；再讀每首歌頁攞 artist／作曲／原出處遊戲 |
| 2 | SilentBlue（API） | 同上，Konami 非 BEMANI 作品 |
| 3 | BEMANIWiki 2nd | 搵專輯頁或遊戲曲目表，補日文 artist 名；相關頁面放喺 Links |
| 4 | Discogs | wiki 配對唔夠好（<62%）先用；可以喺 Hunt tile 個鎖匙掣加 personal token |
| 5 | Web search | 仍然唔夠先用：搜 CD 名，跟住 RemyWiki／Discogs／VGMdb 連結；另有 Google 掣喺瀏覽器開搜尋 |

**Deep** 掣會無論如何行晒全部 5 個來源。

### Spotify／Apple Music 對比

Hunt tile 下面兩粒掣：綠色 **Spotify**、紅色 **Apple Music**。撳落會搵同一張專輯，結果加入 Matches 同 wiki 結果並排；揀邊個，表入面就用粉紅格顯示同你檔案嘅分別。

- **Apple Music**：用公開嘅 iTunes Search API，唔使登入；先搵日本 store（保留日文名）再搵美國 store。
- **Spotify**：Spotify 只會畀已登記嘅 app 攞專輯資料。免費：去 [Spotify Developer Dashboard](https://developer.spotify.com/dashboard) → Create app（Redirect URI 填 `http://127.0.0.1`，剔 Web API）→ 將 Client ID 同 Client Secret 貼入 Spotify 掣隔離個鎖匙掣。只會儲喺你部機。未設定之前，Spotify 掣會帶你去 open.spotify.com 搜尋。

## Library（成個收藏）

右上角揀 **Library**：

- 第一次撳 **Rescan**，將整個音樂 folder 建立索引。之後只會重讀有改過嘅檔案，原檔唔會被修改。
- **作曲家**：打作曲家或者任何化名（例如 `dj TAKA`）。app 會讀 RemyWiki 嘅化名表同 BEMANI 歌曲表，搵晒你收藏入面所有相關嘅歌。
  - 每首會分「Sure / Likely / Check」三級，並寫明用咗邊個化名、負責咩角色。
  - 「TAKA」「M」呢類短化名，一定要歌名都對得上先算數。
- 作曲家配對分四級：**Sure**（有作曲、歌名完全一樣）、**Arrangement**（只係編曲）、**Likely**（credit 有化名，或者係佢首歌嘅 remix）、**Check**。
- **全系列 boss 曲**：IIDX、DDR、GITADORA／GF & DM、pop'n music、REFLEC BEAT、DANCERUSH，資料來自 RemyWiki 約 280 個版本頁同歌曲 Trivia。SOUND VOLTEX、jubeat、NOSTALGIA 冇 EXTRA STAGE，改用 BEMANIWiki 歌曲評論入面寫明嘅**活動最終解禁曲**（例如「暁光の翼篇」最終解禁曲、LIGHT CHAT、Mission DELTA），不過 BEMANIWiki 只係部分活動有寫。IIDX 1st–6th style、DANCE aROUND、Polaris Chord 要自己加。
- **歌曲系列**：例如 DDR 嘅 MAX、PARANOiA、TRIP MACHINE、Yvya 嘅 Constellation of Orion，資料來自 RemyWiki 嘅系列方塊同「part of … song series」句子。
- **Deep check**：逐首讀返結果嘅 RemyWiki 頁（每次 40 頁，有 cache），加一欄「Series」同按系列篩選。
  - 可以按版本同角色篩選。
  - **Edit list** 可以刪除錯嘅、手動加漏咗嘅（1st–6th style RemyWiki 冇結構化資料，要自己補）。
- 結果表：
  - **Export Excel**：一撳即刻問你儲存位置；
  - **Add to playlist**：加入播放清單；
  - **Copy to drive…**：先顯示大小同目的地剩餘空間，「One per song」會每首只揀一個檔案（無損優先），有三種 folder 排列，完成後寫 `.m3u8`。**只會複製，唔會移動或刪除原檔。**

## 播放器

- 表最左邊每首歌有 ▶（即播）同 ＋（加入 playlist）。
- 播緊歌嘅時候撳另一首嘅 ▶：嗰首會擺喺 playlist 而家呢首嘅下一首，然後即刻播。
- Playlist 只記檔案 path，所以可以由幾個唔同 album 揀歌；轉 folder 都唔會停。
- 右邊 **Queue** tab：拖拉排序、上下移、移除、改名 **Save**（儲喺 `%LOCALAPPDATA%\OctoPusMusicHunter\playlists`）、載入／附加已儲存嘅 playlist、匯出／匯入 `.m3u8`（foobar2000、VLC、MusicBee 都用得）。
- 下面播放條：上一首／播放／下一首、shuffle、repeat（全部／單曲）、拖動進度、音量；鍵盤 `Space`、`Ctrl+←/→`、Windows 媒體鍵都得。
- 播到：MP3、FLAC、M4A/AAC、OGG/Opus、WAV、AIFF（AIFF 會即時轉做 WAV cache，原檔唔會郁）。APE／WavPack／WMA／DSF 播唔到。
- 關 app 再開，上次嘅 playlist 會留低。

網上結果 cache 喺 `%LOCALAPPDATA%\OctoPusMusicHunter\cache`（7 日），設定喺同一個 folder 嘅 `settings.json`。

## 支援格式

讀寫：FLAC、MP3、M4A/AAC、OGG/Opus、APE、WavPack、WAV/AIFF（ID3）。WMA 只讀。

## 由 source 重新 build

```powershell
python -m pip install pywebview pyinstaller mutagen requests beautifulsoup4 lxml pillow
.\build.bat
```

開發時直接行：`python octopus_music_hunter.py`（`$env:OBH_DEBUG=1` 開 DevTools）。

## 結構

```
octopus_music_hunter.py   視窗 + Python⇄JS API
hunter/library.py       掃 folder、讀 tag／封面／txt、專輯摘要
hunter/tags.py          mutagen 統一讀寫
hunter/hunt.py          搜尋流程、評分、track 配對、改動建議
hunter/sources/         remywiki+silentblue (mediawiki.py)、bemaniwiki、discogs、websearch
ui/                     介面（index.html / app.css / app.js）
```
