# 笛子

C、D、E、F、G 五个调的竹笛，孔位由声学模型算出，可以 3D 打印。

[**打开网页**](https://qiuxue-yee.github.io/bamboo-flute-customizer/zh/) · [论文（英文 PDF）](paper/paper.pdf) · [打印说明](models/PRINTING.zh.md) · [English](README.md)

![五支笛子，从 C 调（680 mm）到 G 调（480 mm）](models/renders/dizi-all-keys.jpg)

## 这是什么

一支笛子只适合吹一个调，所以吹笛子的人往往有好几支。这个仓库里有 C、D、E、F、G 五个调的设计：

- 用声学模型算出来的孔位和孔径；
- 按这些数据生成的打印零件，STL 和 3MF：[C](https://github.com/qiuxue-yee/bamboo-flute-customizer/releases/download/models-v1/dizi-C.zip)、[D](https://github.com/qiuxue-yee/bamboo-flute-customizer/releases/download/models-v1/dizi-D.zip)、[E](https://github.com/qiuxue-yee/bamboo-flute-customizer/releases/download/models-v1/dizi-E.zip)、[F](https://github.com/qiuxue-yee/bamboo-flute-customizer/releases/download/models-v1/dizi-F.zip)、[G](https://github.com/qiuxue-yee/bamboo-flute-customizer/releases/download/models-v1/dizi-G.zip)；
- 一篇论文，只问一个问题：D 调笛子按比例缩短成 G 调，为什么吹不准；
- 一个网页，可以转动笛子、看指法、听每个音。声音是根据算出来的共振合成的。

## 怎么做的

1. **算音高。** 用 transmission matrix 模型，跟着声波走过管子、孔、笛膜和嘴，算出每种指法的音高。另写了一套三维 finite element 计算来核对。（[acoustics](acoustics/README.md)）
2. **定孔位。** 用优化程序移动孔的位置、调整大小，直到第一个八度都准，手指也按得到。
3. **做模型。** 围着这些孔生成竹节、接头、笛塞和刻花。做好的模型再量一遍，放回声学模型里重算。（[models](models/README.md)）

## 结果

所有数值都是算出来的。100 音分是一个半音。

| 问题 | 答案 | 出处 |
|---|---|---|
| 第一个八度准吗？ | 五个调都在 5.5 音分以内；算上三维计算和它的网格误差，最差的音大约低 9 音分 | [notes_*.json](acoustics/results)、[核对](acoustics/README.md#checks) |
| 第二个八度呢？ | 不是每个音都准：从低 34 音分到高 22 音分 | [notes_*.json](acoustics/results) |
| 两种算法一致吗？ | 47 种指法，相差 −8.6 到 +3.8 音分 | [fem3d_check.json](acoustics/results/fem3d_check.json) |
| D 调按比例缩短成 G 调会怎样？ | 每个音低 76 到 164 音分。内径也要变细，大约和频率的 −0.6 到 −0.7 次方成正比 | [scaling.json](acoustics/results/scaling.json)、[论文](paper/paper.pdf) |
| 做成打印模型后音高变了吗？ | 第一个八度变了 1.0 到 2.5 音分 | [models](models/README.md#pitch-of-the-finished-shape) |
| 打印机放得下吗？ | 最高的零件 218 mm；所有零件都按 220 × 220 × 250 mm 的打印机切过片 | [slicing.json](models/results/slicing.json) |

## 不足

- 既公布了尺寸又公布了实测共振的笛子，只找到一支。和它相比，模型的前两个共振平均低 62 和 68 音分。每个音低得差不多，起伏只有 8 和 5 音分。[原因只弄清了一部分。](acoustics/README.md#where-the-offset-against-the-measured-bangdi-comes-from) 所以音和音之间的距离比较可信，整支笛子的高低没那么可信，可以用调音接口来调。
- 嘴对音高的影响，用的是别人在西洋长笛上测的数据。光是嘴唇和气息，就能让音高变动大约 26 音分（一个标准差）。
- 模型只算音高。它说不出一个音好不好吹响，也说不出笛膜会怎样改变音色。

## 怎么运行

网页需要 [Node.js](https://nodejs.org) 22 或更新的版本：

```sh
npm ci
npm run dev            # http://127.0.0.1:18173
npm test               # 数据、指法、声音，几秒钟
npm run test:browser   # 生成网页并在浏览器里测试，大约一分钟
```

Windows 上用 Microsoft Edge 测试；其他系统先运行 `npx playwright install chromium`。声学模型和笛子模型的 Python 命令写在 [acoustics](acoustics/README.md#run-it) 和 [models](models/README.md#build-it) 里。

`acoustics/results` 改动以后，运行 `acoustics/.venv/Scripts/python site/build_data.py`，它把网页要用的数字和气压曲线收集到一起。

## 文件夹

| 文件夹 | 内容 |
|---|---|
| [`acoustics`](acoustics) | 声学模型、资料出处、结果、图表 |
| [`models`](models) | 生成笛子的程序、展示模型、图片、打印说明 |
| [`paper`](paper) | 论文的 LaTeX 和 PDF |
| [`site`](site) | 网页：HTML、CSS、JavaScript，用到 three.js |
| [`tests`](tests) | 网页的测试 |

这个仓库以前是一个给笛子加花纹的小工具，旧版本在 Git 历史里。

## 许可证

代码和模型：[MIT](LICENSE)。论文文字：[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.zh-hans)。笛子上刻的字来自马善政毛笔楷书，网页用 EB Garamond 和思源宋体（Noto Serif SC），三种字体都是 [SIL Open Font License](site/public/fonts-licence.txt)。
