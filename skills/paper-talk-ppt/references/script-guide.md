# Speaker script (讲稿) format

One Markdown file beside the PPTX, not embedded as notes. It is for the presenter to rehearse from and glance at.

```markdown
# <短名> 论文讲解讲稿（60 分钟）

本讲稿配合《<文件名>.pptx》（28 页）使用，页码一一对应。论文：<作者>, <题目>, <会议 年份>。

| 部分 | 页码 | 建议时长 |
| --- | --- | --- |
| 开场 | P01–P02 | 约 2 分钟 |
| 01 背景与问题 | P03–P06 | 约 9 分钟 |
| ... | ... | ... |

讲稿中的数字都来自论文正文和附录的实验结果，已对照原文核对。P06 的权重数值、P10 的小例子是讲解用的示意，讲的时候请说明。

## 01 背景与问题（P03–P06）

### P03 多模态融合

<spoken paragraph>
```

Rules:

- **One `### Pxx <短标题>` section per page**, in page order, and a section heading for each part. The section titles follow the slide topics, with no "图 2" or "Table 3".
- **Walk through what is on the page in reading order.** Every card, point and number on the slide gets mentioned, so the presenter never wonders "what do I say about this box?" Pages with a figure tell the presenter how to read it: what the axes are, which line or row to look at, and what the takeaway is.
- **Spoken Chinese.** Use short sentences, "我们", "大家看", and natural transitions into the next page. Formulas are read in words (e.g. "w 等于 α 乘 u 加 β").
- **Length.** About 200 spoken characters per minute. Text-heavy pages run about 350–500 characters, figure and table pages about 180–300. The total should come to roughly 70–80% of the talk length, leaving room for pauses and questions.
- **Honesty.** Mark illustrative numbers as made up. State the paper's own limitations separately from your critique. Where the slide simplifies something, such as a condition the theorem needs, the script says the precise version.
- **Derivation and worked-number pages.** Read each step in words and say why it is allowed ("logistic 损失是凸的，所以可以用 Jensen"). For a worked example, say the inputs are made up, then walk each scenario: the arithmetic, the result, and what it means. Mark your own interpretations ("论文说借鉴多任务学习，我的理解是……").
- **Searched facts.** Facts from step 3's research (venue, code link, follow-up work) are said as found, not as the paper's own words: "这篇之后，xx 年 yy 会议上的 zz 工作……". Keep the facts JSON `fact_id`s out of the spoken text, but make sure each follow-up item in the script exists in that file.
- **Keep it in sync.** Every time the slides change, update the affected sections and the time table.
