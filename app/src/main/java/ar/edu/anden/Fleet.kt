package ar.edu.anden

import android.content.ContentValues
import android.content.Context
import android.database.sqlite.SQLiteDatabase
import android.database.sqlite.SQLiteOpenHelper
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import retrofit2.http.GET

data class Robot(val id: String, val sector: String, val battery: Int, val reviewed: Boolean = false)

interface FleetApi {
    @GET("fleet") suspend fun read(): List<Robot>
}

class FleetStore(context: Context) : SQLiteOpenHelper(context, "anden.db", null, 2) {
    override fun onCreate(db: SQLiteDatabase) {
        db.execSQL("CREATE TABLE fleet(id TEXT PRIMARY KEY, sector TEXT NOT NULL, battery INTEGER NOT NULL)")
        db.execSQL("INSERT INTO fleet VALUES ('DEMO-01','Taller (muestra)',68)")
        createInspections(db)
    }
    override fun onUpgrade(db: SQLiteDatabase, oldVersion: Int, newVersion: Int) {
        if (oldVersion < 2) createInspections(db)
    }

    private fun createInspections(db: SQLiteDatabase) {
        // Registro local independiente: reemplazar una ronda no borra una inspección.
        db.execSQL("CREATE TABLE inspections(robot_id TEXT PRIMARY KEY NOT NULL)")
    }

    fun read(): List<Robot> = readableDatabase.rawQuery(
        """SELECT f.id,f.sector,f.battery,i.robot_id IS NOT NULL
           FROM fleet f LEFT JOIN inspections i ON i.robot_id = f.id ORDER BY f.id""", null
    ).use { cursor ->
        buildList {
            while (cursor.moveToNext()) add(
                Robot(cursor.getString(0), cursor.getString(1), cursor.getInt(2), cursor.getInt(3) != 0)
            )
        }
    }

    fun markReviewed(id: String) {
        writableDatabase.execSQL("INSERT OR IGNORE INTO inspections(robot_id) VALUES (?)", arrayOf(id))
    }

    fun replace(rows: List<Robot>) {
        val db = writableDatabase
        db.beginTransaction()
        try {
            db.delete("fleet", null, null)
            rows.forEach { robot ->
                val values = ContentValues().apply {
                    put("id", robot.id)
                    put("sector", robot.sector)
                    put("battery", robot.battery)
                }
                db.insertOrThrow("fleet", null, values)
            }
            db.setTransactionSuccessful()
        } finally {
            db.endTransaction()
        }
    }
}

class InvalidRoundException(robot: Robot) : IllegalArgumentException(
    "Ronda rechazada: batería de ${robot.id} fuera de 0..100 (${robot.battery}%). Se conserva la copia válida."
)

class FleetRepository(context: Context) {
    private val store = FleetStore(context)
    private val api = Retrofit.Builder().baseUrl("http://localhost:8765/")
        .addConverterFactory(GsonConverterFactory.create()).build().create(FleetApi::class.java)

    fun local() = store.read()
    fun markReviewed(id: String): List<Robot> {
        store.markReviewed(id)
        return local()
    }
    suspend fun refresh(): List<Robot> {
        val rows = api.read()
        // Validar la respuesta completa antes de abrir la transacción o borrar la copia válida.
        rows.firstOrNull { it.battery !in 0..100 }?.let { throw InvalidRoundException(it) }
        store.replace(rows)
        return local()
    }
    fun close() = store.close()
}
