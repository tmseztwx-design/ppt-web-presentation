# 查找和调用网页展演动效

从[完整目录](目录.md)先确定风格及页型，再按正文需要选包。每个动效目录有中文名、调用 ID、别名、原作出处、关键帧、参数示例和回归动作。制作方法的入口沿用原参考文件。

## 在 Codex 中调用

说「用 $ppt-web-presentation 的方块翻面换字，把第一章标题接到第二章标题」。只知道动作时可说「用红白方块那个转场」，也可明确说「用 tile-flip」。希望先试效果时，补一句「先给我能拖动和回退的预览」。

制作者读取命中包的 README 和 example.json，替换真实标题、材料和讲述停点。名称有歧义时用旁边的标题、作品和类别辨认。找不到对应包时先看[目录](目录.md)或[既有方案](../references/visual-patterns.md)。

## 从终端调用

在技能目录运行。

```bash
python3 scripts/library.py list --group 风格 --style 新闻报刊
python3 scripts/library.py list --group 内容呈现动效 --subcategory 转场动效
python3 scripts/library.py taxonomy --json
python3 scripts/library.py show '红白方块'
python3 scripts/library.py build tile-flip /tmp/tile-flip.html
```

双击生成的 HTML 即可离线查看，支持播放、暂停、拖动、键盘调整进度，以及到结尾后重播。输出路径需为新文件。替换内容时可传入 JSON 文件，例如设定 `{"before":"第一章","after":"第二章","note":"研究设计","duration":1700}`，再用 `--config` 指定路径。示例配置可作参数参考。完全离线和配色校准在项目实际交付件上另测。

## 接进已有网页 PPT

将[舞台样式](../assets/motion/stage.css)和[组件运行时](../assets/motion/runtime.js)随项目一起复制，或内联进最终单文件。调用实例的进度由项目原有状态控制。

```html
<link rel="stylesheet" href="stage.css">
<div id="chapter-transition" role="group"></div>
<script src="runtime.js"></script>
<script>
  const stage = document.getElementById('chapter-transition');
  const transition = PptMotion.mount(stage, {
    id: 'tile-flip',
    title: '章节转场',
    before: '问题',
    after: '证据',
    note: '第二章',
    columns: 9,
    rows: 5
  });

  // 项目已有的放映控制向 seek 传入 0 至 1。
  transition.seek(0);
</script>
```

- `seek(0)`、`seek(1)` 分别渲染旧场景和新场景。任意顺序调用同一进度都得到同一画面，可接入回退、拖动、目录跳转和减少动效。
- 下一步返回或离开场景时调用 `destroy()`。同一个容器只保留一个实例。实例不监听全局导航按键，动画播放调度由项目负责。
- 在逐项讲解场景里，把预期停点映射到进度，而后保持静止。图片、正文、来源和关键信息仍交给项目语义层。调用组件时可覆盖舞台颜色变量与字级，替换示意图形。
- 预览使用通用文字和图形。实际采用同一物件、同一份证据或图片时，沿用项目的真实数据、资产身份与出处。
- 一个目录代表一种主机制。相近变体在目录下列别名；有独立分镜和不同输入的变体用自己的 ID。新增包时更新 `catalog.json` 并运行 `python3 scripts/library.py directory`，再验证实际输入和回退。

[pptmaker 编排与改稿](../references/pptmaker-content-workflow.md) · [训练规则](../training/训练规则.md) · [原稿编排](../references/content-to-stage.md) · [制作与输入](../references/production-playbook.md) · [维护办法](../references/maintenance.md)
