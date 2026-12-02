package cl.inacap.kori

import org.json.JSONObject
import java.net.URL
import javax.net.ssl.HttpsURLConnection

/** Error HTTP del intermediario: 401, 422, 429, 502, 504... */
class ErrorHttp(val codigo: Int) : Exception("HTTP $codigo")

data class Lectura(val temp: Double, val alarma: Boolean, val min: Double, val max: Double)

/**
 * Habla SOLO con el intermediario, siempre por HTTPS (puerto 8443).
 * La app no conoce la IP de la tarjeta ni su token. Llamar dentro de withContext(Dispatchers.IO).
 */
class ApiIntermediario(ip: String) {
    private val base = "https://$ip:8443"

    fun login(usuario: String, clave: String): String =
        pedir("POST", "/login", null, JSONObject().put("usuario", usuario).put("clave", clave)).getString("token")

    fun lectura(token: String): Lectura = leer(pedir("GET", "/temperatura", token, null))

    fun cambiarRango(token: String, min: Double, max: Double): Lectura =
        leer(pedir("POST", "/rango", token, JSONObject().put("min", min).put("max", max)))

    fun silenciar(token: String): Lectura =
        leer(pedir("POST", "/alarma", token, JSONObject().put("silenciar", true)))

    fun logout(token: String) { pedir("POST", "/logout", token, null) }

    private fun leer(j: JSONObject) =
        Lectura(j.getDouble("temp"), j.getBoolean("alarma"), j.getDouble("min"), j.getDouble("max"))

    private fun pedir(metodo: String, ruta: String, token: String?, cuerpo: JSONObject?): JSONObject {
        val c = URL(base + ruta).openConnection() as HttpsURLConnection
        try {
            c.requestMethod = metodo
            c.connectTimeout = 5000
            c.readTimeout = 8000
            c.setRequestProperty("Accept", "application/json")
            if (token != null) c.setRequestProperty("Authorization", "Bearer $token")
            if (cuerpo != null) {
                c.doOutput = true
                c.setRequestProperty("Content-Type", "application/json; charset=utf-8")
                c.outputStream.use { it.write(cuerpo.toString().toByteArray()) }
            }
            val codigo = c.responseCode
            if (codigo !in 200..299) throw ErrorHttp(codigo)
            return JSONObject(c.inputStream.bufferedReader().use { it.readText() })
        } finally {
            c.disconnect()
        }
    }
}
