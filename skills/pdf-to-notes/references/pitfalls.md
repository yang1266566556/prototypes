# PDF、文字层、版本与转录

这份说明配合 `SKILL.md` 使用。它不收录某本书、某个书库或某台电脑上的目录。换一台机器、换一个能跑 shell 的 agent，判断方式不变。

`scripts/pdf_tools.py probe` 把**每一页**的非空白字符数加总，再除以**总页数**（空页也算进分母），然后把平均数四舍五入到整数（恰好 `.5` 时进位）。印出来的那个整数就是分类用的数：

| 四舍五入后的平均数 | 判定 |
|---|---|
| ≥ 200 | 文字型 |
| 50–199 | 混合 |
| ≤ 49 | 图片/扫描型 |

技能说明里的表格把 200 同时写进了「≥200」和「50–200」。工具按文字型优先：刚好 200 走路线 A，不渲染。几页有字、其余是空白的扫描件，分母仍是总页数，所以不会被少数文字页抬成文字型。

官方接口变更以所安装版本的发行说明为准：<https://scikit-learn.org/stable/whats_new.html>。下面列出的是 1.4–1.9 这段里，课件截图最容易踩中的几项，以及发行说明里写明的生效版本。转录前先在脚本头记下 `sklearn.__version__`。

## PDF 本身

- 先 `probe`。文字型不要整本渲染；图片/扫描型不要指望 `text` 给出正文。体积大、页数多、又几乎没有文字层的文件，直接走渲染。
- 后端顺序是 PyMuPDF，然后 poppler（`pdftotext` / `pdftoppm`），最后才是 PATH 上的 `workbuddy-pdf`。输出里的「后端」是这次真正用上的那一个。某一个没安装就跳过，不要把流程绑死在其中一个上。
- 默认的 `text` **不会**给 `pdftotext` 加 `-layout`。双栏串了，再对那几页单独用 `pdftotext -layout`，或者渲染后看图。
- 加密或权限口令打不开时，三个后端都会失败。不要编一页正文出来充数。
- 文件页码和纸上印的页码经常不一致（封面、前言、罗马数字）。笔记里的 `pN` 用 PDF 文件页，需要时再注明纸上页码。
- 文字层显示「有很多字」，但抽出来是乱码或方框：字体编码坏了。这些页改走路线 B，不要把乱码整理成笔记。

## 文字层

| 现象 | 原因 | 处理 |
|---|---|---|
| 双栏论文左右栏接成一条 | 抽取顺序按坐标，不是按栏 | 关键段看图核对；或只对这几页用 `pdftotext -layout` |
| 每页开头或结尾是同一行 | 页眉、页脚、纸上页码写进了文字层 | 看同一行在多少页里重复，重复的从正文里拿掉，只在体例里说明一次 |
| 公式、表格、图注空着或错位 | 它们是矢量、图片或特殊字体，不在文字层里 | 只渲染这几页，不要用空字符串假装公式 |
| 某一页 `text` 是空的 | 这一页没有文字层，多半是扫描或纯图 | 整本若已是图片/扫描型，走路线 B；混合型只补这几页 |
| 单词中间多了连字符 | 排版在行末断开了单词 | 连回去之前先看图。代码里的 `-` 可能是真的标识符，看不清就写 `<?>` |
| `fi`、`fl` 缺字或粘在一起 | 连字被收成一个字形 | 对照放大图改这一处，不要全文查找替换 |

页眉过滤按**出现频次**做，不要按「第几行」写死。有的页眉只在章首页变一次，有的页脚就是正文的一部分。

## 代码截图

文字层里 `import` / `def` / `In [` 出现 0 次，不能说明没有代码。课件几乎都把代码放在截图里。

- 不要写像素、行距或墨迹密度的检测器。这些在已知有代码的章节上也会是 0。
- 先 `sheet`（48 页一张）标出候选页，再 `zoom`（4 页一张）逐字抄。不要拿联系表当转录图，也不要逐页把原图塞进对话。
- 数字矩阵、公式、伪代码不是代码。只抄等宽的程序文本。
- 逐字抄，不修正。拼写错误、注释和代码不一致、大小写不一致，全部保留。
- 每一块标页码，例如 `（p196–197）`。看不清写 `<?>`，不猜。
- 截图里的 `In [n]:` 和输出一起留下。它是后面改写可运行脚本时的对照，不是可以删掉的提示符垃圾。
- 抄完落在文件里。对话里只留「页码 → 这份文件」的索引。

改写成能运行的脚本时：

- 文件名 `ch<章>_<内容>.py`。文件头写页码、对应小节、以及和原文的差异（包括为了能运行而改的参数名）。
- 路径用 `Path(__file__).resolve().parents[n]` 再拼接。不要写盘符，不要写某一台电脑的用户目录。
- 中文图：`font.sans-serif` 先列课件里出现的字体，再列这台机器可能有的字体，并设置 `axes.unicode_minus=False`。图能保存不代表中文没有变成方框；交付时要看过图。
- 固定随机种子。课件故意不固定时，在文件头说明，不要私下补一个种子让结果「更稳定」。
- 逐个运行，把真实输出记下来。跑不通就改脚本，不改笔记里已经写上的期望值，也不要编一个看起来合理的数。

## scikit-learn 1.4–1.9

旧课件的 import 和默认值经常停在更早的版本。1.4 到 1.9 上直接跑，常见的是 `TypeError: unexpected keyword argument`，或者脚本能跑但数字和截图对不上。对不上时，同时记下截图上的数和这次运行的数，并写明版本，不要只留一个。

下面「移除」都指发行说明里写明的版本。1.7 排到 1.9 才生效的项，按那个预告处理；换环境后用 `python -c "import sklearn; print(sklearn.__version__)"` 再核对一次。

### 1.4 起就会让旧截图直接报错或换结果

- `LogisticRegression(penalty="none")` 的字符串 `"none"` 在 1.4 移除，当时应写成 `None`。到了 1.8，`penalty` 参数本身也被弃用（计划 1.10 移除）：`penalty="l2"` 改为 `l1_ratio=0`，`"l1"` 改为 `l1_ratio=1`，`"elasticnet"` 改为 `0 < l1_ratio < 1`，无惩罚改为 `C=np.inf`。
- `OneHotEncoder(sparse=...)` 的 `sparse` 在 1.2 弃用、1.4 移除，改成 `sparse_output=`。
- `Bagging*`、`AdaBoost*`、`RFE` 等的 `base_estimator` 在 1.2 改名为 `estimator`，1.4 移除旧名字。
- `KMeans` 和 `MiniBatchKMeans` 的 `n_init` 默认值在 1.4 改为 `"auto"`。`"auto"` 在 `init="k-means++"` 时只做 1 次初始化，`init="random"` 时仍是 10。更早的课件省略 `n_init` 时，默认是 10。簇标签和 inertia 都会变。要对照截图就把当时的 `n_init` 写进脚本，并在文件头说明这是为了对照，不是截图里原文就有。

### 1.4 弃用、1.6 移除

- `mean_squared_error(..., squared=False)` 和 `mean_squared_log_error(..., squared=False)` 不能再用来取平方根。改用 `root_mean_squared_error` 和 `root_mean_squared_log_error`。
- `make_scorer(..., needs_proba=True)` 改为 `response_method="predict_proba"`。`needs_threshold=True` 改为 `response_method=("decision_function", "predict_proba")`。
- `HDBSCAN(algorithm="kdtree")` / `"balltree"` 改为 `"kd_tree"` / `"ball_tree"`。
- `AgglomerativeClustering(metric=None)` 和 `FeatureAgglomeration(metric=None)` 改为用默认值，不要传 `None`。
- `make_sparse_spd_matrix(dim=...)` 改为 `n_dim=`。
- `SGDClassifier` 和 `SGDOneClassSVM` 的属性 `loss_function_` 已删除，不要再读取。

### 1.5 前后

- `BayesianRidge` 和 `ARDRegression` 的 `n_iter` 在 1.5 移除，改用 `max_iter`。
- `log_loss(..., eps=...)` 的 `eps` 在 1.5 移除。
- `KMeans.predict(..., sample_weight=...)` 的 `sample_weight` 在 1.5 移除。
- `LogisticRegression` 和 `LogisticRegressionCV` 的 `multi_class` 在 1.5 弃用，发行说明写明 1.8 移除。三类及以上内部始终走 multinomial。还要 one-vs-rest 时，写成 `OneVsRestClassifier(LogisticRegression(...))`。
- `TSNE(n_iter=...)` 在 1.5 弃用，计划 1.7 移除，改用 `max_iter`。
- `precision_recall_curve(..., probas_pred=...)` 改为 `y_score`（计划 1.7 移除旧名）。
- `brier_score_loss(..., y_prob=...)` 改为 `y_proba`（计划 1.7 移除旧名）。
- 分类标签若是 `bytes`，1.5 起弃用，计划 1.7 直接报错。截图里的 `b"yes"` 要先确认是不是纸上真有字节串，再决定解码，不要默默换成 `str`。

### 1.6 到 1.8

- `pairwise_distances` 和 `check_pairwise_arrays` 的 `assert_all_finite` 改名为 `ensure_all_finite`。`force_all_finite` 计划在 1.8 移除。
- `make_scorer` 的 `response_method=None` 计划在 1.8 移除；不传时等价于 `"predict"`。
- 1.7 起，`LogisticRegression(solver="liblinear")` 再做多分类 one-vs-rest 会被弃用，计划 1.8 报错。要么换支持 multinomial 的 solver，要么外包一层 `OneVsRestClassifier`。
- 1.8 起 `LogisticRegression` 的 `n_jobs` 不再起作用，并计划在 1.10 移除。不要靠它「开多核加速」，也不要因为它还写在截图里就认为结果会并行。

### 发行说明排在 1.9 的默认值

这些是 1.7 写明要在 1.9 变化的项。对照截图时把参数写死，避免默认值一变结果就漂：

- `ColumnTransformer` 的 `force_int_remainder_cols` 已无效果，计划 1.9 移除。
- `ElasticNetCV`、`LassoCV`、`MultiTaskElasticNetCV`、`MultiTaskLassoCV` 的 `n_alphas` 计划 1.9 移除。个数或候选值都写到 `alphas`（整数或数组）。
- `MDS` 的默认 `n_init` 计划从 1.9 起改为 1。

### 比 1.4 更老、但截图里仍常见

- `sklearn.cross_validation` 和 `sklearn.grid_search` 早已不在。交叉验证和网格搜索在 `sklearn.model_selection`。
- `sklearn.externals.joblib` 不要再 import。
- `SGDClassifier(loss="log")` 一类旧名字改为 `loss="log_loss"`。
- pandas 的 `DataFrame.append` 已删除，截图里若是 `df.append(...)`，可运行版用 `pandas.concat`，并在文件头写明这是改写，不是原文。

## 高频错误

| 现象 | 不要这样处理 |
|---|---|
| `grep` 不到代码 | 不要宣布这章没有代码，先看图 |
| 看不清一个标识符 | 不要挑一个「更像」的名字，写 `<?>` |
| 运行结果和笔记里的期望值不同 | 不要改期望值去迎合这次运行 |
| 为了能 import 而改了参数名 | 不要假装截图里就是新参数；写进文件头的差异列表 |
| 路径在自己机器上能跑 | 不要把盘符或用户目录写进脚本 |
| 图保存成功 | 不要不打开就说中文标签和课件一致 |
| 联系表上的字小 | 不要在联系表上逐字转录，改 `zoom` |
| 整章文字层贴进对话 | 不要整本读入；用 `grep -n "^## p"` 定位后再按行读 |

## 方法论陷阱

把截图改成能跑的脚本时，最容易「跑通了，但已经不是这一页在做的事」。

- **泄漏。** 在划分训练/测试之前对全部行 `fit` `StandardScaler`、特征筛选或目标编码，测试集就参与了预处理。截图没写清顺序时，不要为了分数更好而自行调整顺序；缺的步骤用 `<?>` 标出。
- **补出来的划分。** 页面没有 `train_test_split` 或折数时，不要自己加一个划分再把新分数写成本页结论。
- **看过测试集再选模型。** 幻灯片最后一页往往是试过很多模型之后的最好结果。可运行版要把页面上实际写出的那一个模型抄下来，不要再搜一轮然后只报告更好的。
- **删数据。** 缺值、异常行、类别不平衡，页面没删就不要删。删了才能跑，就在文件头说明删了什么、为什么，并保持笔记里的原文期望值不动。
- **默认值冒充原文。** `random_state`、`n_init`、`n_jobs`、solver、惩罚项都可能不在截图里，但会改变输出。补上它们只是为了可重复，必须和原文差异放在一起说明。
- **跨版本比精确打印。** 系数、簇编号、交叉验证分数不要要求与旧截图逐位相同。记下形状、键和容差；截图上的具体数字原样留在笔记里。
- **伪代码当 Python。** 赋值箭头、数学下标、自然语言步骤不要改写成「大概等价」的库调用。那是另一份实现，不是转录。
- **只看退出码。** 进程退出码 0 只能说明没抛异常。还要看图是否空白、标签是否成了方框、输出形状是否和 `Out[n]` 一致。

## 交付前

和 `SKILL.md` 的交付清单对齐：哪些页逐页核对，哪些只是抽样；文字是抽取的还是看图转录的；哪一条结论和原文相反，为什么；哪一段没跑通，替代方案是什么。看图转录要写明可能有识别误差。没跑通的命令，不要补一个虚构输出。
