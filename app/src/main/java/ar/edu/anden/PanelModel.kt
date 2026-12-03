package ar.edu.anden

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

data class PanelState(
    val rows: List<Robot> = emptyList(),
    val selectedId: String? = null,
    val busy: Boolean = false,
    val status: String = "",
    val lowBatteryOnly: Boolean = false
) {
    // La ficha se resuelve desde la ronda completa, nunca desde la lista filtrada.
    val detail: Robot?
        get() = rows.find { it.id == selectedId }

    val visibleRows: List<Robot>
        get() = if (lowBatteryOnly) rows.filter { it.battery < 30 } else rows
}

class PanelModel(app: Application) : AndroidViewModel(app) {
    private val repo = FleetRepository(app)
    private val current = MutableStateFlow(PanelState())
    val state = current.asStateFlow()

    init { load(false) }

    fun inspect(robot: Robot) = current.update { it.copy(selectedId = robot.id) }

    fun setLowBatteryOnly(enabled: Boolean) = current.update { it.copy(lowBatteryOnly = enabled) }

    fun load(remote: Boolean) = perform(
        status = if (remote) "Actualización recibida" else "Copia local",
        failure = "Lectura fallida. Podés reintentar."
    ) { if (remote) repo.refresh() else repo.local() }

    fun markReviewed() {
        val id = current.value.detail?.id ?: return
        perform("Revisión guardada", "No se pudo guardar la revisión. Podés reintentar.") {
            repo.markReviewed(id)
        }
    }

    private fun perform(status: String, failure: String, operation: suspend () -> List<Robot>) {
        if (current.value.busy) return
        current.update { it.copy(busy = true) }
        viewModelScope.launch {
            try {
                val rows = withContext(Dispatchers.IO) { operation() }
                current.update { previous ->
                    previous.copy(
                        rows = rows,
                        selectedId = previous.selectedId?.takeIf { id -> rows.any { it.id == id } },
                        status = status
                    )
                }
            } catch (cancel: CancellationException) {
                throw cancel
            } catch (invalid: InvalidRoundException) {
                current.update { it.copy(status = invalid.message.orEmpty()) }
            } catch (error: Exception) {
                current.update { it.copy(status = failure) }
            } finally {
                current.update { it.copy(busy = false) }
            }
        }
    }
    override fun onCleared() { repo.close() }
}
