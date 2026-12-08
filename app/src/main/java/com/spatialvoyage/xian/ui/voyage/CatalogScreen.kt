package com.spatialvoyage.xian.ui.voyage

import android.util.Log
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.pico.spatial.ui.design.PicoTheme
import com.pico.spatial.ui.design.Text
import com.pico.spatial.ui.platform.containers.LocalSpatialNavigator
import com.pico.spatial.ui.platform.containers.OpenStageResult
import com.pico.spatial.ui.platform.containers.StageStyle
import com.spatialvoyage.xian.data.repository.TourHistory
import com.spatialvoyage.xian.domain.model.VoyageCatalog
import com.spatialvoyage.xian.ui.voyage.components.Cover
import com.spatialvoyage.xian.ui.voyage.components.TourButton
import com.spatialvoyage.xian.ui.voyage.components.VoyageColors
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.launch

@Composable
internal fun CatalogScreen(catalog: VoyageCatalog, history: TourHistory, modifier: Modifier = Modifier) {
    val navigator = LocalSpatialNavigator.current
    val coroutine = rememberCoroutineScope()
    var cityIndex by remember { mutableIntStateOf(0) }
    var siteIndex by remember(cityIndex) { mutableIntStateOf(0) }
    var busy by remember { mutableStateOf(false) }
    var failed by remember { mutableStateOf(false) }
    val city = catalog.cities[cityIndex]
    val site = city.sites[siteIndex]
    Column(modifier.fillMaxSize().padding(32.dp), verticalArrangement = Arrangement.spacedBy(18.dp)) {
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.Bottom) {
            Text(city.name, color = VoyageColors.ink, style = PicoTheme.typography.displayMedium)
            Text(site.district, color = VoyageColors.ink, style = PicoTheme.typography.titleMedium)
        }
        val (totalSeen, totalTotal) = catalog.cityProgress(city, history::observed)
        if (totalTotal > 0) {
            val totalText = catalog.label("progress")
                .replace("{seen}", totalSeen.toString())
                .replace("{total}", totalTotal.toString())
            val totalHeading = if (totalSeen == totalTotal) "$totalText · ${catalog.label("complete")}" else totalText
            Text(totalHeading, color = VoyageColors.ink, style = PicoTheme.typography.labelLarge)
        }
        if (catalog.cities.size > 1) {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                catalog.cities.forEachIndexed { i, option ->
                    TourButton(option.name, selected = i == cityIndex, enabled = !busy) {
                        cityIndex = i
                        failed = false
                    }
                }
            }
        }
        if (city.sites.size > 1) {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                city.sites.forEachIndexed { i, option ->
                    TourButton(option.shortName, selected = i == siteIndex, enabled = !busy) {
                        siteIndex = i
                        failed = false
                    }
                }
            }
        }
        Cover(site, Modifier.fillMaxWidth().weight(1f))
        Row(
            Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(24.dp),
        ) {
            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(5.dp)) {
                Text(site.name, color = VoyageColors.ink, style = PicoTheme.typography.headlineMedium)
                Text(if (failed) catalog.label("failed") else site.lead,
                    color = VoyageColors.ink, style = PicoTheme.typography.bodyLarge)
                if (site.brief.isNotBlank()) {
                    Text(site.brief, color = VoyageColors.ink, style = PicoTheme.typography.labelLarge)
                }
                val observed = history.observed(site.id)
                if (site.observationCount > 0) {
                    val progress = catalog.progress(site, observed)
                    val heading = if (site.isComplete(observed)) "$progress · ${catalog.label("complete")}" else progress
                    Text(heading, color = VoyageColors.ink, style = PicoTheme.typography.labelLarge)
                }
            }
            TourButton(site.enterLabel, selected = true, enabled = !busy) {
                busy = true
                failed = false
                coroutine.launch {
                    try {
                        val result = navigator.openStage(site.id, style = StageStyle.Full)
                        failed = result !is OpenStageResult.Allowed
                    } catch (error: CancellationException) {
                        throw error
                    } catch (error: Exception) {
                        Log.e("CityTraces", "Unable to open ${site.id}", error)
                        failed = true
                    } finally {
                        busy = false
                    }
                }
            }
        }
    }
}
