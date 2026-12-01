package com.spatialvoyage.xian.ui.voyage

import android.util.Log
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import com.pico.spatial.ui.platform.containers.LocalSpatialNavigator
import com.spatialvoyage.xian.data.repository.TourHistory
import com.spatialvoyage.xian.domain.model.Site
import com.spatialvoyage.xian.domain.model.VoyageCatalog
import com.spatialvoyage.xian.ui.voyage.components.TourScene
import com.spatialvoyage.xian.ui.voyage.components.VisitorPanel
import kotlinx.coroutines.launch

private const val CATALOG_WINDOW_ID = "Default"

@Composable
internal fun TourScreen(site: Site, catalog: VoyageCatalog, history: TourHistory) {
    var view by remember(site.id) { mutableStateOf(site.views.first()) }
    var status by remember(site.id) { mutableStateOf(TourStatus.Loading) }
    var attempt by remember(site.id) { mutableIntStateOf(0) }
    var inspecting by remember(view.id) { mutableStateOf(false) }
    var needsAnotherLook by remember(view.id) { mutableStateOf(false) }
    val observed = history.observed(site.id)
    val onInspect = { inspecting = true }
    val navigator = LocalSpatialNavigator.current
    val coroutine = rememberCoroutineScope()
    var catalogMinimized by remember(navigator) { mutableStateOf(false) }
    val sceneSettled = status != TourStatus.Loading
    LaunchedEffect(navigator, sceneSettled) {
        if (!catalogMinimized) {
            catalogMinimized = navigator.minimizeWindowContainer(CATALOG_WINDOW_ID)
            Log.i("CityTraces", "Catalog minimized=$catalogMinimized")
        }
    }
    DisposableEffect(navigator) {
        onDispose { navigator.restoreWindowContainer(CATALOG_WINDOW_ID) }
    }
    key(attempt) {
        val markerText = view.discovery?.let { catalog.label("marker").replace("{title}", it.title) }
        TourScene(site, view, markerText, onInspect = onInspect,
            onLoaded = { status = TourStatus.Open }, onLoadFailed = { status = TourStatus.Failed }) {
            VisitorPanel(
                site = site, catalog = catalog, viewpoint = view, status = status,
                inspecting = inspecting, needsAnotherLook = needsAnotherLook, observed = observed,
                onView = { view = it },
                onInspect = onInspect,
                onAnswer = { answer ->
                    view.discovery?.let { discovery ->
                        needsAnotherLook = answer != discovery.answer
                        if (!needsAnotherLook) history.record(site.id, view.id)
                    }
                },
                onRetry = { status = TourStatus.Loading; attempt++ },
                onExit = {
                    coroutine.launch {
                        navigator.restoreWindowContainer(CATALOG_WINDOW_ID)
                        navigator.closeStage()
                    }
                },
            )
        }
    }
}

internal enum class TourStatus { Loading, Open, Failed }
