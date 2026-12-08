# 模型与验收

## 0.4.4 启动器图标同源修复

- **根因**：云端 0.4.3 被驳回「安装包图标与后台图标不符」。APK launcher 图标为旧矢量 `drawable/ic_garden`（暗底 + 金门 glyph），与后台市场 `vibelab-assets/icon.png`（兵马俑大厅实拍）不同源。
- **修复**：入库可复现脚本 `scripts/make_launcher_icon.py`，从后台 `icon.png`（1024×1024）同源纯缩小再生全密度图标。legacy 五密度（48/72/96/144/192px）全幅源图 cover；adaptive 前景全幅源图 cover 满 108dp 画布，背景为源图四角均值纯色，monochrome 层复用前景；`mipmap-anydpi-v26/ic_launcher.xml` 三层引用齐全。Manifest 图标改为 `@mipmap/ic_launcher`，旧矢量删除，全仓零残留。
- **同源证据**：本地圆形/圆角方形蒙版模拟渲染与后台 icon.png 并排比对，构图、裁切与色彩一致（`_optimize/demo4/icon-fix-sims/`）。
- **构建**：`:app:testDebugUnitTest` 11 例通过；`:app:assembleDebug` / `:app:assembleRelease` 构建成功；Lint 0 错误，告警 17 条（既有 11 条 + 本轮新增 6 条：5 条 `IconLauncherShape` 全幅填满方形、1 条 `ObsoleteSdkInt` v26 目录限定）；三份 GLB 字节未变；spec→catalog/preview 管线产物 0 diff。
- **遗留待办**：真机桌面 launcher 实际蒙版裁切效果以设备渲染为准；真机读字距离、坐姿舒适度与持续运行性能尚未戴机复查。

## 0.4.3 看点史实补注

- **补注范围**。七个看点解说在既有观察描述后追加史实背景，题干、选项、答案、站位说明与景点档案未改；三条纯观察描述（甲片形制、砖券工艺、塔内楼梯）不补注。
  - 兵马俑一号坑：1974 年发现于临潼西杨村，长方形军阵；军阵以前锋横队、纵深纵队与两侧、西端翼卫后卫分段。
  - 永宁门：西安城墙正南门，隋唐时称安上门，明洪武年间拓筑城墙后定名永宁门；瓮城与月城、闸楼、箭楼、正楼等层层拱卫城门。
  - 大雁塔：始建于唐永徽三年（652），玄奘为安置从西域带回的经书、佛像与舍利奏请修建；底层石门门楣线刻题材为佛像；为现存最早、规模最大的唐代四方楼阁式砖塔（类别限定保留）。
- **来源**。秦始皇帝陵博物院、央广网、中国日报网、西部网、西安城墙官网、陕西省地方志办公室、西安市地方志办公室、新华网、UNESCO 1442；链接登记于 `docs/requirements.md`，解说正文不放 URL。「传为阎立本手笔」属传闻归属，未写入文案。
- **管线**。文案录入 `design/design-spec.json`，经 `tools/build_preview.py` 再生 `catalog.json`、`preview.html` 与色板；离线预览内嵌 spec 与磁盘 spec 逐字节相等；`preview.js` 未改。
- **构建**。`:app:testDebugUnitTest` 11 例通过（解析/聚合 7 例 + 姿态 4 例）；`:app:assembleRelease` 构建成功；Lint 0 错误（既有版本/依赖类警告 11 条）；三份 GLB 字节未变。
- **遗留待办**。真机读字距离、坐姿舒适度与持续运行性能尚未戴机复查；塔内全景贴图降采样后的真机清晰度也待具备头显复测条件后再核对。

## 0.4.2 总进度、解析单测与文档规范

- **跨景点总进度**。导览页按当前城市派生看点总进度（只统计有答题看点的站位），原生与离线网页同源求和；复用既有进度文案与完成标识，不新增存储键。
- **解析可测化**。目录解析抽为不依赖 org.json/Android 的纯函数，Repository 负责读资产并转原始结构；补解析、缺省口径、聚合计数与越界守卫单测。解析行为与现网一致。
- **文档规范**。README 补 LICENSE 链接与第三方素材许可索引（指向本文件）；开发计划看点计数订正为 10。
- **构建**。`:app:testDebugUnitTest` 11 例通过（解析/聚合 7 例 + 姿态 4 例）；`:app:assembleRelease` 构建成功；Lint 0 错误（既有版本/依赖类警告）。
- **遗留待办**。真机读字距离、坐姿舒适度与持续运行性能尚未戴机复查；塔内全景贴图降采样后的真机清晰度也待具备头显复测条件后再核对。

## 0.4.1 塔内全景贴图降采样

- **贴图调整**。大雁塔塔内 360° 实拍全景（材质 `Interior photographed panorama`，站位 `tower-interior`）由 6144×3072 JPEG 降采样至 4096×2048，保持等距柱状 2:1；沿用 JPEG、3 通道无 alpha、sRGB，未改贴图角色与采样器，未补画或放大细节。成品 679,798 字节（原 2,264,321 字节）。
- **回归核对**。本地 headless 预览改前/改后同机位并排截图核对：佛像发髻与衣纹、红色楼梯扶手与栏杆、券窗、玻璃展柜、绿色出口标识仍可辨，看点标记位置未漂移，渐变无色块、无可见糊化。该核对仅为本地渲染回归，不代替真机清晰度复核。
- **构建**。`:app:testDebugUnitTest` 4 例通过；`:app:assembleRelease` 构建成功；Lint 0 错误（既有版本/依赖类警告）。
- **遗留待办**。真机读字距离、坐姿舒适度与持续运行性能尚未戴机复查；本轮贴图降采样后的真机清晰度也待具备头显复测条件后再核对。

## 0.4.0 交互与档案

- **开源许可**。仓库根补 Apache-2.0 LICENSE，Copyright 2026 wangyangke。
- **答题反馈**。选择后即时标识对错：正确项铜绿、误选项陶土红，并配 ✓/✗ 文案；答错可重选重试，答对写入本机进度并解锁解说。
- **完成标识**。单景点看点全部解锁后，目录与展签进度行显示「已参观完」；不做成就体系或跨景点进度墙。
- **景点档案**。三处景点各补一段背景说明（目录简介区展示），文案取自既有史料与验收资料：
  - 兵马俑一号坑：一号坑是秦始皇陵博物院展出的陪葬坑，遗址东西长 230 米、南北宽 62 米。坑道为局部格局三维复原，以夯土隔梁与俑列展现空间关系；近景秦俑由 Tripo 生成，背景俑阵采用授权扫描网格。
  - 城墙永宁门：永宁门是西安城墙南侧的正门，由月城、箭楼、正楼与瓮城组成。外观模型来自 FUNES.WORLD 现场摄影测量与原始贴图，远处天空与采集范围外的铺地为补衬。
  - 大雁塔：大雁塔在大慈恩寺内，现存七层砖塔，是丝绸之路长安至天山廊道路网的遗产点之一。塔外为实地采集模型，塔内为现场 360° 实拍；底层石门框与门楣保留唐代线刻。
- **构建**。`:app:testDebugUnitTest` 4 例通过；`:app:assembleRelease` 构建成功；Lint 0 错误（既有版本/依赖类警告）。
- **遗留待办**。真机读字距离、坐姿舒适度与持续运行性能尚未戴机复查；塔内 6144×3072 全景贴图待复测清晰度后再评估是否降采样到 4096×2048 量级。

## 0.3.0 实景素材

- **永宁门**。摄影测量网格和原始色彩贴图由 Fengze Cao、Yixuan Xie 采集，FUNES.WORLD 发布。转换为 GLB 时按城墙尺度校正、剔除脱离主体的扫描碎片、压缩贴图，并匹配总览、墙顶与门洞站位。远处天空和采集范围外的铺地是补衬。[模型档案](https://funes.world/entities/yongning-gate-of-xi-an-city-wall/models/hqgwksmaymagebr6vpub90a2) · [城墙尺度](https://zygh.xa.gov.cn/ztzl/yhyshj/ggcx/cgal/1777896435710697474.html) · [墙顶渲染](screenshots/yongning-rampart.jpg)
- **大雁塔**。塔外使用同一团队发布的摄影测量网格和原贴图，塔内使用 FUNES.WORLD 的全景照片，从拍摄点环顾。塔外网格按约 64 米校正高度，塔内照片缩放并投到球面。两个站点的 FUNES 素材遵循 CC BY-NC 4.0。[大雁塔原模](https://funes.world/entities/giant-wild-goose-pagoda/models/abya6svig3kzhozcwzxz6q28) · [塔内实拍](https://funes.world/entities/giant-wild-goose-pagoda/panoramas/g4nhj9hp11h2sia4cz69y44r) · [塔高资料](https://www.silkroadshow.cn/relics_15_show.html) · [许可](https://creativecommons.org/licenses/by-nc/4.0/)
- **大雁塔封面**。源義信拍摄的塔外实景，裁切与缩放沿用 CC BY-SA 4.0。[原照片与许可](https://commons.wikimedia.org/wiki/File:2023-10-10_Giant_Wild_Goose_Pagoda_%E5%A4%A7%E9%9B%81%E5%A1%94_01.jpg)
- **一号坑**。封面使用 Bencmq 的馆内全景，经裁切与缩放，沿用 CC BY-SA 3.0。坑道三维复原参照照片调整地面颗粒、陶土色与天窗照明。[照片来源](https://commons.wikimedia.org/wiki/File:Terracotta_Pit_1_Pano.JPG) · [许可](https://creativecommons.org/licenses/by-sa/3.0/) · [新版近景](screenshots/pit-v03.jpg)

## 近景秦俑

参考图和模型均由 Tripo 生成。以灰陶立姿武士为参考构图，选用图生 3D 精细几何与精细 PBR 贴图。独立 GLB 有 44,629 个三角面，贴图边长最高 2048 像素。运行资产校正到 1.77 米，足底对齐铺砖，两个近景站位各放一尊。生成参考图和三维模型共使用 70 点。[Tripo 图生 3D](https://developers.tripo3d.ai/zh/docs/generation-image-to-model/standard)

- [参考图](../art/tripo/warrior-reference.png) · [Tripo 成品预览](screenshots/tripo-warrior.png)
- [独立秦俑 GLB](../art/tripo/qin-warrior.glb) · [Tripo 原始 GLB](../art/tripo/qin-warrior-source.glb)
- [坑道近景](screenshots/pit-trench.jpg) · [队列侧望](screenshots/pit-detail.jpg) · [PICO 模拟器侧望](screenshots/pico-detail.jpg)

## 运行验证

| 项目 | 结果 |
| --- | --- |
| PICO Emulator 6.1.0 | 三个景点均进场复测。检查一号坑近景、永宁门总览与墙顶、大雁塔外观、默认进入塔内全景和返回导览。点塔内标记作答后，进度写入本地。[塔内画面](screenshots/pico-v03-interior.jpg) |
| 离线网页 | 三处景点、十个站位与十个看点通过。包括答错重试、解锁解释、刷新保留进度、塔内拖动和 760 像素宽视图 |
| Android 构建 | APK 已签名，四个单元测试通过。Android Lint 为 0 错误、7 警告。三份 GLB 在 APK、网页内嵌文件和项目资产中逐字节一致 |
| UI 规格 | JSON Schema、表面规则和 SpatialUI R1–R10 检查通过 |
| PICO 真机 | 待复查读字距离、坐姿舒适度与持续运行性能 |

进入 Stage 后按窗口 ID 最小化导览，退出前恢复该窗口。[PICO Spatial SDK · SpatialNavigator](https://developer.picoxr.com/spatial-api/6.1.9/spatialui/platform/com.pico.spatial.ui.platform.containers/-spatial-navigator/index.html)

## 史料与其余俑阵

展厅、坑道和三处观察位置是根据资料制作的遗址示意。三维场景中的 156 尊陶俑用于展现局部队列。博物院的一号坑资料提供遗址尺寸、布局和发掘背景。[秦始皇帝陵博物院 · 一号坑](https://www.bmy.com.cn/pitone.html)

背景俑阵使用 John Fino 扫描、Scan the World 发布的三件素材。项目进行解码、减面、着色和摆放，扫描衍生网格遵循 CC BY-NC-SA 4.0。[Warrior](https://zenodo.org/records/21671020) · [Warrior 2](https://zenodo.org/records/21678909) · [Warrior 3](https://zenodo.org/records/21353189) · [许可文本](https://creativecommons.org/licenses/by-nc-sa/4.0/)
