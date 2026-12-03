package ar.edu.anden

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.selection.toggleable
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.Alignment
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.unit.dp

@Composable
fun Board(
    state: PanelState,
    refresh: () -> Unit,
    inspect: (Robot) -> Unit,
    setLowBatteryOnly: (Boolean) -> Unit,
    markReviewed: () -> Unit
) {
    MaterialTheme {
        LazyColumn(Modifier.fillMaxSize().padding(horizontal = 16.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp)) {
            item {
                Button(onClick = refresh, enabled = !state.busy) { Text("Actualizar flota") }
                Text(if (state.busy) "Leyendo…" else state.status)
            }
            state.detail?.let { robot ->
                item {
                    Card(Modifier.fillMaxWidth()) {
                        Column(Modifier.padding(12.dp)) {
                            Text("Ficha · ${robot.id}", style = MaterialTheme.typography.titleLarge)
                            Text("${robot.sector} · Batería ${robot.battery}%")
                            Text(if (robot.reviewed) "Revisada" else "Sin revisar")
                            Button(onClick = markReviewed, enabled = !state.busy) {
                                Text("Marcar como revisada")
                            }
                        }
                    }
                }
            }
            item {
                Row(
                    Modifier.fillMaxWidth().toggleable(
                        value = state.lowBatteryOnly,
                        role = Role.Checkbox,
                        onValueChange = setLowBatteryOnly
                    ).padding(vertical = 8.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Checkbox(checked = state.lowBatteryOnly, onCheckedChange = null)
                    Text("Solo batería baja")
                }
                Text("Unidades (${state.visibleRows.size})", style = MaterialTheme.typography.titleMedium)
            }
            items(state.visibleRows, key = { it.id }) { robot ->
                OutlinedButton(onClick = { inspect(robot) }, modifier = Modifier.fillMaxWidth()) {
                    Text("${robot.id} · ${robot.sector} · ${robot.battery}%")
                }
            }
        }
    }
}
