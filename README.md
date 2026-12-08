# 城迹 · 西安

从西安导览进入兵马俑一号坑、城墙永宁门和大雁塔。永宁门与大雁塔外观采用摄影测量模型。大雁塔还有塔内 360° 实拍。一号坑以馆内照片作封面，坑道使用三维复原。点选看点并回答观察题，解锁解释和本地进度。PICO OS 6 原生版与离线网页共用 GLB。

- [离线 Web 试玩](design/preview.html) · [PICO 0.4.2 测试 APK](releases/city-traces-xian-0.4.2-debug.apk)
- [产品需求](docs/requirements.md) · [空间 UI](design/design-doc.md) · [开发计划](docs/development-plan.md)
- [Tripo 近景陶俑](art/tripo/qin-warrior.glb) · [验收与素材来源](docs/verification.md)

## 构建

JDK 21、Android SDK 36、Kotlin 2.0.21、PICO Spatial SDK 6.1.9。目标设备为 PICO OS 6 ARM64。Android Studio 打开本目录可直接使用随项目提供的 GLB。命令行构建和检查如下。

```sh
./gradlew :app:assembleDebug :app:testDebugUnitTest :app:lintDebug
```

修改 UI 规格后，用 `npm --prefix design ci` 安装 Web 工具链，再执行 `python3 tools/build_preview.py` 刷新网页、原生目录数据和色板。GLB 场景可直接用于原生与网页。原生的城市、景点和视点由 `catalog.json` 定义，模型由 `SpatialView` 加载。

## 三维制作

`tools/build_pit.py` 制作展厅、夯土隔梁与铺地，并组合几种陶俑的细节层级。`tools/place_tripo_warrior.mjs` 将独立 Tripo PBR 模型归一化到 1.77 米，校正足底与朝向，并在场景内替换两处前排位置。[原始 Tripo 模型](art/tripo/qin-warrior-source.glb) · [图生 3D 参考图](art/tripo/warrior-reference.png)

`tools/build_scanned_landmark.py` 将 FUNES.WORLD 的 OBJ 和贴图整理成场景 GLB。它会清理脱离主体的碎片、校正朝向和比例，并将大雁塔的塔内实拍附加为单独站位。`tools/tone_pit.mjs` 校正一号坑三维环境的材质和天窗。素材、改动和复测记录见[模型与验收](docs/verification.md)。

## 许可

本项目源码采用 [Apache-2.0](LICENSE.txt)。第三方素材（摄影测量模型、封面照片、扫描陶俑等）的来源与许可见[模型与验收](docs/verification.md)。
