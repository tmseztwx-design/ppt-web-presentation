# PPT网页制作 · ppt-web-presentation

把文稿转成由讲者掌握节奏、帮助观众理解的网页式PPT。

当前技能版本：**1.8.0**（2026-12-12）。

这是一套供AI制作代理读取的技能与方法库，覆盖内容转译、视觉叙事、关系构图、交互状态、动效、屏幕适配、验收及离线交付。制作时由代理使用所在环境的文件、浏览器和开发工具完成实现；仓库本身不附带通用的一键生成器。

## 能帮助完成什么

- 从原稿识别主张、解释、证据与限定，分配到主画面、讲者口述、细读和备查材料。
- 用场景和页内步骤组织案例、时间线、并列分析、比较表与主体关系。
- 让字体、版式、图片、材质和动效共同表达内容特色。
- 设计讲者控制的推进、回退、材料展开和返回，保留连续观看位置。
- 按需要规划讲者备注、双屏确认与恢复、排练计时、低性能模式和同页动作计划。
- 网页同时需要静态备份或可编辑PPTX时，映射讲述状态并核对原生对象、排版及交互损失。
- 验证内容、构图、连续动作、目标屏幕与实际离线文件。
- 根据明确的用户反馈维护技能，保留有效方法，记录适用条件和验证边界。

适用于网页式PPT、HTML幻灯片、课堂汇报、交互式演讲展演及其改版。不作为普通营销网站开发规范，也不独立承担原生PPTX导出。

新增方法由代理在具体项目中实现与验证；本仓库没有捆绑现成的在线编辑器、双屏运行时、PPTX导出器或语音识别引擎。

## 调用已整理的动效

[查看完整目录](library/目录.md)。先按风格选择封面、目录和结束页，再选内容呈现动效、内容视觉呈现与内容编排。验收与交付列在制作支持。目录保留 24 个可运行包及原有制作方法，并增加风格与页型说明。动效示例可导出为本地 HTML，也可用现有讲述状态控制。

```bash
python3 scripts/library.py list --group 风格 --style 新闻报刊
python3 scripts/library.py list --group 内容呈现动效 --subcategory 转场动效
python3 scripts/library.py show '红白方块'
python3 scripts/library.py build tile-flip /tmp/tile-flip.html
```

[阅读调用和接入方式](library/README.md) · [查看旧方案与作品依据](library/来源与承接.md)

## 内容编排与训练

[从文稿分析到改稿的 pptmaker 方法](references/pptmaker-content-workflow.md)联读原稿、制作指令、可辨认的成品改版和后续反馈，给出逐段标注、上屏分配、讲述停点及按症状修改的办法。

[每日训练规则](training/训练规则.md)由用户发出开始指令，完整轮按当前目录一次登记每个子类。候选的来源、练习目标、验证和用户意见有逐项记录。只有用户接受的候选才进入正式素材库。

## 安装

在支持本地技能的代理环境中，将仓库完整放入该环境的技能目录，保留目录名`ppt-web-presentation`以及内部相对路径。

对于本地Codex，在目标目录尚不存在时，可以使用：

```bash
git clone https://github.com/tmseztwx-design/ppt-web-presentation.git "$HOME/.codex/skills/ppt-web-presentation"
```

也可将克隆位置改为`$CODEX_HOME/skills/ppt-web-presentation`，前提是该环境实际设置并使用了`CODEX_HOME`。私有仓库克隆需要相应GitHub访问权限；仓库可见性以GitHub当前设置为准。

已有同名目录时先备份并比较差异，不直接覆盖本地修订。重新打开会话或按所用环境的技能刷新方式加载。未提供技能发现机制的环境，可先让代理读取[SKILL.md](SKILL.md)作为任务指南。

## 使用示例

```text
使用 $ppt-web-presentation，依据附件中的文稿制作网页式PPT。
场景是课堂投影，由讲者点击推进，并提供可直接打开的离线HTML。
忠于原稿，区分主张和解释，先理清关系，再决定构图与动效。
```

```text
使用 $ppt-web-presentation，优化当前网页展演的关系图和讲述顺序。
保留已经认可的字体、配色和结尾；完整过程在同一场景内推进。
```

```text
更新 $ppt-web-presentation：请复盘本次修改，判断哪些经验可迁移，
整合到现有参考文件，并补充适用条件、回归方法和版本记录。
```

只要求方案时交付方案；要求实现时完成实现与相应验证。是否发布、发布到哪里以及使用什么宿主工具，按当前任务授权和可用能力决定。

## 目录

| 文件 | 用途 |
| --- | --- |
| [SKILL.md](SKILL.md) | 技能入口、核心决策与按需读取路线 |
| [content-to-stage.md](references/content-to-stage.md) | 原稿到展示、理解变化、内容去向与分步编排 |
| [research-arrangement-example.md](references/research-arrangement-example.md) | 使用章节树、原稿证据和讲者停点编排研究汇报 |
| [presentation-design-practice.md](references/presentation-design-practice.md) | 多部作品中的讲述编排、液态玻璃、线条分合、曲折时间轴与主题分镜 |
| [publicis-case-study.md](references/publicis-case-study.md) | 品牌章节、关系动效、按键归属和交付复验的实例 |
| [composition-grammar.md](references/composition-grammar.md) | 关系到空间、图表分流、图片叙事与构图验收 |
| [theme-and-motion.md](references/theme-and-motion.md) | 论证与视觉、全篇节奏、主题材质与语义动效 |
| [production-playbook.md](references/production-playbook.md) | 状态、输入、画布、字体、实现与离线交付 |
| [presenter-and-rehearsal.md](references/presenter-and-rehearsal.md) | 讲稿与步骤、双屏确认和恢复、计时排练及现场工具 |
| [output-adapters.md](references/output-adapters.md) | 网页状态到静态／原生输出、可编辑性、单位及目标软件验证 |
| [visual-patterns.md](references/visual-patterns.md) | 按内容关系选择视觉与交互方案 |
| [lessons.md](references/lessons.md) | 失败模式、修正方法及经验适用边界 |
| [maintenance.md](references/maintenance.md) | 技能维护、走读场景与版本记录 |
| [project-brief.md](assets/project-brief.md) | 可按项目需要填写的工作单 |
| [agents/openai.yaml](agents/openai.yaml) | 宿主界面的显示与默认提示信息 |

参考文件按任务读取，不需要每次全部加载。报纸、轮盘、漩涡或特定配色是条件性方案，不是所有项目的固定模板。

## 校验

Python 3标准库即可运行仓库级检查：

```bash
python3 scripts/validate_skill.py
```

检查技能入口的固定元数据字段、相对引用、Markdown表格／代码围栏、第三方许可文件及意外打包的私人路径等。它不执行技能中的命令、不访问外链，也不能证明设计质量、浏览器兼容性或离线成品可用；这些须按具体制作任务实际验收。

GitHub Actions会在推送与拉取请求时运行相同检查。

## 来源与许可

技能来自网页展演制作与修改复盘；1.2.0还吸收了Hugo He的[PPT Master](https://github.com/hugohe3/ppt-master)中适合的规划与视觉方法，并适配为网页场景与状态模型。没有捆绑上游生成器、图标、模板或模型服务。

1.3.0对照审读了[PptxGenJS](https://github.com/gitbrent/PptxGenJS)、[PPTist](https://github.com/pipipi-pikachu/PPTist)和[归藏网页PPT技能](https://github.com/op7418/guizang-ppt-skill)，补充现场演讲、多窗口状态、动画计划、保真截图与多载体适配。新增规则以本技能语言自主编写，未收录三库的代码、模板、Schema、图片、提示词或校验脚本。具体提交、许可、吸收范围和未验证项见第三方声明；方法审读不代表已经运行过这些项目。

本仓库原创内容暂保留全部权利，未授予通用开源使用许可，见[LICENSE](LICENSE)。第三方材料继续受其原许可约束，详见[第三方声明](THIRD_PARTY_NOTICES.md)和[上游MIT许可](references/ppt-master-license.txt)。
