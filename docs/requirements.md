# 城迹 · 西安

**空间文旅导览**　Android Kotlin Compose · PICO Spatial SDK

用户从西安导览选择兵马俑一号坑、永宁门或大雁塔，进入可转头观察的空间。切换固定观察站位，点选看点回答一题，解锁该构造的说明。

## 0.3 版范围

| 内容 | 验收 |
| --- | --- |
| 城市与景点 | 西安展示三处可进入的景点。城市、景点、视点、说明、看点和模型通过数据配置 |
| 一号坑 | 导览封面为馆内实拍，三维复原包含保护大厅、夯土隔梁、俑列、铺地与坑沿。前排采用 Tripo 秦俑，其余俑列使用授权扫描网格 |
| 城墙永宁门 | 使用摄影测量和原始贴图。由城门总览切换到瓮城侧墙和正楼门洞，观察箭楼、瓮城和砖券 |
| 大雁塔 | 使用实地采集的外观三维模型。查看全塔、券门和层叠檐口，可进入塔内 360° 实拍 |
| 观察 | 三处景点共十个站位。塔内全景在原拍摄点环顾，三维场景可从不同站位观察空间关系 |
| 解说与互动 | 点击原位看点或使用展签按钮。作答后解锁说明，答错可重试，已解锁的解释和进度存在本机 |
| 返回 | 可随时从参观台回到城市导览。场景加载失败时提供返回和重试 |

一号坑位于西安市临潼区。博物院资料记录该遗址东西长 230 米、南北宽 62 米。虚拟坑道是体验视点，场景以部分格局演绎夯土隔梁和陶俑列阵的空间关系。[秦始皇帝陵博物院 · 一号坑](https://www.bmy.com.cn/pitone.html) · [央广网 · 秦始皇兵马俑军阵](https://www.cnr.cn/2008tf/dejwlmtsxx/mhca/200803/t20080325_504745172.html) · [中国日报网 · 沉默的军团](https://cnews.chinadaily.com.cn/a/202011/03/WS5fa0f90da3101e7ce972d082.html)

## 建筑资料

- 永宁门模型用瓮城、门洞、门楼和墙顶步道展示空间关系。[西安市自然资源和规划局 · 永宁门段](https://zygh.xa.gov.cn/ztzl/yhyshj/ggcx/cgal/1777896435710697474.html) · [西部网 · 西安城门名字沿革](http://m.cnwest.com/faxian/a/2022/09/20/20927159.html) · [西安城墙官网 · 简史变迁](http://www.chinaxiancitywall.com/list.php?cid=43&pid=2) · [陕西省地方志办公室 · 古城墙](https://dfz.shaanxi.gov.cn/zslm/sxsq/msgj/200611/t20061114_2620126.html)
- 大雁塔保留七层、券门和仿木砖构等便于辨认的形态。大雁塔是丝绸之路长安至天山廊道路网中的一处遗产点。[大慈恩寺资料](https://www.silkroadshow.cn/relics_15_show.html) · [UNESCO 遗产点清单](https://whc.unesco.org/en/list/1442/maps/) · [西安市地方志办公室 · 大雁塔](http://xadfz.xa.gov.cn/xadq/xafw/gtsmgg/5f882feaf8fd1c59662cc354.html) · [陕西省地方志办公室 · 大雁塔](https://dfz.shaanxi.gov.cn/zslm/sxsq/msgj/201405/t20140513_2621734.html) · [新华网 · 文化地标大雁塔](http://www.news.cn/culture/20230510/e66a600ca88a4466b0dd27be56ac50e5/c.html)
