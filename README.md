# 薯仔 🥔 土豆兄弟的 AI 隊友

你用講的，他用講的回你。會跟你一起打、會頂嘴，你倒下的時候會先哄你。

![三個人一起打：左上是你，右上是薯仔，左下是 Jimmy。下面的白條是他們講的話](docs/preview.gif)

左上角是你，右上角是 AI 薯仔，左下角是 AI Jimmy。下面的白條是他們真的講出口的話。

《土豆兄弟》（Brotato）本來就能兩個人同一台電腦玩。這裡把二號玩家換成 AI「薯仔」，還可以再加一個毒舌大姐「Jimmy」當三號。

**English:** A voice-chat AI teammate for Brotato local co-op. You talk, it talks back (Taiwanese Mandarin or Cantonese), plays player 2, buys its own gear, and can take your controller for a moment when you ask. An optional third player, Jimmy, teases it. Movement and dodging come from a modified copy of [BOTato](https://github.com/boardengineer/botato) by boardengineer. The language model listens, talks and sets direction. Windows only. Docs are in Chinese.

## 看影片
- 第 1 集：[我的 AI 隊友嘴太賤](https://youtu.be/sc-V2QZ1btQ)（2027-01-10 上線）
- 第 2 集：[惡夢難度第 17 波](https://youtu.be/Ye-xvPKZ6S4)（2027-01-12 上線）

## 他會什麼
- **聊天**：沒叫名字也會回。說「收聲」就安靜。
- **聽你安排**：「跟著我」「離遠一點」「去撿錢」「你玩遠的我玩近的」。
- **幫你撐一下**：說「薯仔你撐一下」，他幫你走位。搖桿一推就還給你。只走位，不幫你買東西。
- **逛商店**：問他「這個要不要買」。他會看你的錢、屬性和游標停在哪一樣，每間店最多主動推薦一次。
- **記性**：打過幾場、倒在哪一波、你笑過哪句，寫在看得懂的文字檔裡。
- **兩種話**：說「講廣東話」「講國語」就換。

![商店裡，Jimmy 叫你別理薯仔亂報價，薯仔說自己只有 10 塊](docs/shop.png)

逛個商店也會吵架。

## 誰在做什麼
像開自排車：

| 誰 | 管什麼 |
|---|---|
| 程式（BOTato 改的） | 閃怪、走位、買裝備。算得快，所以很強 |
| 語言模型 | 聽你說話、回嘴、決定方向 |

武器本來就會自己開火，你跟他都一樣。

## 用之前一定要知道
- **會開麥克風。** 遊戲在最前面、有人講話的那幾秒，聲音會送到 Google 的 Gemini 去聽寫和回答，也會附上遊戲視窗的畫面。切去別的視窗就不送。旁邊有別人在講話，先跟他說一聲。
- **會花你的錢。** 用的是你自己的 Google Cloud 帳號。我們量到一句大約 0.014 美元，還沒算唸字。程式寫死一天最多 5 美元、一個月最多 60 美元，可以在 `帳.py` 改小。這是程式自己估的，帳單以 Google 為準。
- **錄影預設關著。** 打開的話只存在你的電腦。
- **不動你原本的遊戲。** 第一次開會另外複製一份遊戲和存檔來用。
- **沒有 .dll 或 .exe**，原始碼都在這裡。2026 年 12 月有人在土豆兄弟的工作坊放病毒模組，裝任何模組之前，包括這個，都請先看一眼。

## 裝
看 [安裝.md](安裝.md)。需要會一點 Python，目前沒有一鍵安裝。

## 還不行的
- 只在兩台 Windows 11、遊戲 1.2.0.8 跑過。遊戲更新可能會壞。
- 聽錯是常態，尤其是名字、很短的句子和廣東話。
- 回一句要 2 秒左右，有時更久，所以偶爾會慢半拍。
- 惡夢難度打到過第 17 波，還沒破過。
- 不能指定打哪一隻怪，也不能幫你擋子彈。

## 謝謝
- **[BOTato](https://github.com/boardengineer/botato)**，boardengineer，MIT 授權。薯仔的身體。改過的那份在 `遊戲攻略/土豆模組/開源_BOTato/改過的/`，改過的地方大多標了 `[阿寶改]`。
- 《土豆兄弟》是 Blobfish 的遊戲。這是玩家做的模組，跟官方沒有關係，裡面也沒有遊戲本體。

## 怎麼做出來的
ChloeXChaCha 不會寫程式，負責出點子和試玩。程式是 Claude 寫的，道具評語由 AI 查玩家資料整理，薯仔和 Jimmy 的聲音是 Google 的合成語音。個性是一邊真的玩、一邊改出來的。

授權：MIT，見 [LICENSE](LICENSE)。
