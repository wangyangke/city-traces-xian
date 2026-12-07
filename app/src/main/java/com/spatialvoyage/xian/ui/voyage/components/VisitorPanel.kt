package com.spatialvoyage.xian.ui.voyage.components

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.pico.spatial.ui.design.ButtonDefaults
import com.pico.spatial.ui.design.PicoTheme
import com.pico.spatial.ui.design.Text
import com.spatialvoyage.xian.domain.model.Site
import com.spatialvoyage.xian.domain.model.Viewpoint
import com.spatialvoyage.xian.domain.model.VoyageCatalog
import com.spatialvoyage.xian.ui.voyage.TourStatus

@Composable
internal fun VisitorPanel(
    site: Site, catalog: VoyageCatalog, viewpoint: Viewpoint, status: TourStatus,
    inspecting: Boolean, needsAnotherLook: Boolean, observed: Set<String>,
    onView: (Viewpoint) -> Unit, onInspect: () -> Unit, onAnswer: (Int) -> Unit,
    onRetry: () -> Unit, onExit: () -> Unit,
) {
    val discovery = viewpoint.discovery
    val discoveryOpen = status == TourStatus.Open && inspecting && discovery != null
    val complete = viewpoint.id in observed
    var chosen by remember(viewpoint.id) { mutableIntStateOf(-1) }
    LaunchedEffect(viewpoint.id, inspecting) { if (inspecting) chosen = -1 }
    Column(Modifier.width(780.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        val text = when (status) {
            TourStatus.Loading -> catalog.label("loading")
            TourStatus.Failed -> catalog.label("failed")
            TourStatus.Open -> when {
                !discoveryOpen -> viewpoint.note
                complete -> "${discovery.title} · ${discovery.explanation}"
                needsAnotherLook -> "${discovery.question}\n${catalog.label("reconsider")}"
                else -> discovery.question
            }
        }
        val caption = viewpoint.caption ?: site.caption
        val progress = catalog.progress(site, observed)
        val progressHeading = if (site.isComplete(observed)) "$progress · ${catalog.label("complete")}" else progress
        val heading = if (status == TourStatus.Open && site.observationCount > 0) "$caption　$progressHeading" else caption
        Text(
            text = "$heading\n$text",
            modifier = Modifier.fillMaxWidth()
                // design-style: design-surface view-note
                .background(VoyageColors.ink.copy(alpha = .94f), RoundedCornerShape(18.dp))
                .padding(horizontal = 18.dp, vertical = 10.dp),
            color = VoyageColors.paper,
            style = PicoTheme.typography.bodyLarge,
        )
        if (discoveryOpen && !complete) {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                discovery.choices.forEachIndexed { index, choice ->
                    val isChosen = chosen == index
                    val isRight = discovery.answer == index
                    val stateColors = when {
                        isChosen && isRight -> ButtonDefaults.buttonColors(
                            containerColor = VoyageColors.right, contentColor = VoyageColors.paper)
                        isChosen -> ButtonDefaults.buttonColors(
                            containerColor = VoyageColors.wrong, contentColor = VoyageColors.paper)
                        else -> null
                    }
                    val label = when {
                        isChosen && isRight -> "✓ $choice"
                        isChosen -> "✗ $choice"
                        else -> choice
                    }
                    TourButton(label, onScene = true, colors = stateColors) {
                        chosen = index
                        onAnswer(index)
                    }
                }
            }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
            if (status == TourStatus.Open) {
                site.views.forEach { view ->
                    TourButton(view.name, selected = view == viewpoint, onScene = true) { onView(view) }
                }
                if (discovery != null && !inspecting) {
                    TourButton(catalog.label("discover"), onScene = true, onClick = onInspect)
                }
            }
            if (status == TourStatus.Failed) {
                TourButton(catalog.label("retry"), selected = true, onClick = onRetry)
            }
            TourButton(catalog.label("returnLabel"), onScene = true, onClick = onExit)
        }
    }
}
