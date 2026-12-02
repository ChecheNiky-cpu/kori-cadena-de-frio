package cl.inacap.kori

import android.net.Uri
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.journeyapps.barcodescanner.ScanContract
import com.journeyapps.barcodescanner.ScanOptions
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONException
import java.io.IOException
import java.net.SocketTimeoutException
import javax.net.ssl.SSLException

private val Fondo = Color(0xFF09090B)
private val Tarjeta = Color(0xFF0E0D10)
private val Malva = Color(0xFFC394BB)
private val Rosa = Color(0xFFE3B5DA)
private val Coral = Color(0xFFFF6B7A)
private val Verde = Color(0xFF4ADE80)

private val IP_VALIDA = Regex("^((25[0-5]|2[0-4]\\d|1?\\d?\\d)\\.){3}(25[0-5]|2[0-4]\\d|1?\\d?\\d)$")

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            MaterialTheme(colorScheme = darkColorScheme(primary = Malva, background = Fondo, surface = Tarjeta, onPrimary = Fondo)) {
                Surface(color = Fondo, modifier = Modifier.fillMaxSize()) { KoriApp() }
            }
        }
    }
}

@Composable
fun KoriApp() {
    var ip by rememberSaveable { mutableStateOf("192.168.") }
    var usuario by rememberSaveable { mutableStateOf("") }
    var clave by remember { mutableStateOf("") }                          // la clave no se guarda
    var token by rememberSaveable { mutableStateOf<String?>(null) }       // solo en memoria
    var lectura by remember { mutableStateOf<Lectura?>(null) }
    var minTxt by rememberSaveable { mutableStateOf("") }
    var maxTxt by rememberSaveable { mutableStateOf("") }
    var ocupado by remember { mutableStateOf(false) }
    var mensaje by remember { mutableStateOf<String?>(null) }
    val alcance = rememberCoroutineScope()

    val escaner = rememberLauncherForActivityResult(ScanContract()) { r ->
        val c = r.contents
        if (c != null) {
            val u = Uri.parse(c)
            val host = u.host
            if (u.scheme == "kori" && host != null && IP_VALIDA.matches(host)) { ip = host; mensaje = null }
            else mensaje = "QR no válido para Kori"
        }
    }

    // Llama al intermediario fuera del hilo principal y traduce cada error a un mensaje simple
    fun ejecutar(accion: suspend (ApiIntermediario) -> Unit) {
        if (ocupado) return
        if (!IP_VALIDA.matches(ip.trim())) { mensaje = "La IP no es válida. Ejemplo: 192.168.43.20"; return }
        val api = ApiIntermediario(ip.trim())
        alcance.launch {
            ocupado = true; mensaje = null
            try {
                accion(api)
            } catch (e: ErrorHttp) {
                mensaje = when (e.codigo) {
                    401 -> if (token == null) "Usuario o clave incorrectos" else "Tu sesión venció: entra de nuevo"
                    422 -> "El intermediario rechazó el dato enviado"
                    429 -> "Demasiados intentos: espera un minuto"
                    502 -> "La tarjeta rechazó la orden: revisa el token del intermediario"
                    504 -> "La tarjeta no responde: ¿está en la misma red?"
                    else -> "Error ${e.codigo} del intermediario"
                }
                if (e.codigo == 401) token = null
            } catch (e: SSLException) {
                mensaje = "Certificado rechazado: no es el de tu intermediario o tu IP cambió"
            } catch (e: SocketTimeoutException) {
                mensaje = "El intermediario no respondió a tiempo"
            } catch (e: IOException) {
                mensaje = "Sin conexión con el intermediario: revisa IP, red y firewall"
            } catch (e: JSONException) {
                mensaje = "Respuesta inesperada del intermediario"
            } finally {
                ocupado = false
            }
        }
    }

    // Actualiza la lectura cada 5 s mientras haya sesión
    LaunchedEffect(token) {
        val t = token ?: return@LaunchedEffect
        while (true) {
            try {
                val l = withContext(Dispatchers.IO) { ApiIntermediario(ip.trim()).lectura(t) }
                lectura = l
                if (minTxt.isEmpty()) { minTxt = l.min.toString(); maxTxt = l.max.toString() }
            } catch (e: CancellationException) {
                throw e
            } catch (e: ErrorHttp) {
                if (e.codigo == 401) { token = null; mensaje = "Tu sesión venció: entra de nuevo"; return@LaunchedEffect }
            } catch (e: Exception) { /* se reintenta en 5 s */ }
            delay(5000)
        }
    }

    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(24.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)
    ) {
        Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            Text("Kori", fontSize = 32.sp, color = Color.White)
            Text("氷", fontSize = 32.sp, color = Rosa)
        }
        val sesion = token
        if (sesion == null) {
            // ---------- 1. Iniciar sesión ----------
            Panel {
                Text("Conéctate a tu intermediario", color = Color.White)
                OutlinedTextField(ip, { ip = it.take(15) }, Modifier.fillMaxWidth(), singleLine = true,
                    label = { Text("IP del intermediario (tu PC)") },
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Uri))
                OutlinedButton({
                    escaner.launch(ScanOptions().setDesiredBarcodeFormats(ScanOptions.QR_CODE)
                        .setPrompt("Apunta al QR del intermediario").setBeepEnabled(false))
                }, Modifier.fillMaxWidth()) { Text("Escanear QR con la IP") }
                OutlinedTextField(usuario, { usuario = it.take(32) }, Modifier.fillMaxWidth(), singleLine = true,
                    label = { Text("Usuario") })
                OutlinedTextField(clave, { clave = it.take(64) }, Modifier.fillMaxWidth(), singleLine = true,
                    label = { Text("Clave") }, visualTransformation = PasswordVisualTransformation(),
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password))
                Button({
                    ejecutar { api ->
                        val nuevo = withContext(Dispatchers.IO) { api.login(usuario.trim(), clave) }
                        clave = ""
                        lectura = withContext(Dispatchers.IO) { api.lectura(nuevo) }
                        token = nuevo
                    }
                }, Modifier.fillMaxWidth(), enabled = !ocupado) { Text(if (ocupado) "Conectando..." else "Entrar") }
                Text("Se conectará a https://${ip.trim()}:8443", fontSize = 12.sp, color = Color.White.copy(alpha = .55f))
            }
        } else {
            // ---------- 2. Monitor ----------
            val l = lectura
            Panel {
                Text("Temperatura actual", color = Color.White)
                Text(if (l == null) "-- °C" else "${l.temp} °C", fontSize = 44.sp, color = Color.White)
                Text(
                    if (l == null) "Leyendo..." else if (l.alarma) "● ALARMA: fuera de rango" else "● Normal",
                    color = if (l?.alarma == true) Coral else Verde
                )
                if (l != null) Text("Rango permitido: ${l.min} a ${l.max} °C", fontSize = 12.sp, color = Color.White.copy(alpha = .6f))
            }
            Button({ ejecutar { api -> lectura = withContext(Dispatchers.IO) { api.silenciar(sesion) } } },
                Modifier.fillMaxWidth(), enabled = !ocupado && lectura?.alarma == true) { Text("Silenciar alarma") }
            Panel {
                Text("Rango de temperatura (-40 a 125 °C)", color = Color.White)
                Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                    OutlinedTextField(minTxt, { minTxt = it.take(6) }, Modifier.weight(1f), singleLine = true,
                        label = { Text("Mín °C") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal))
                    OutlinedTextField(maxTxt, { maxTxt = it.take(6) }, Modifier.weight(1f), singleLine = true,
                        label = { Text("Máx °C") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal))
                }
                OutlinedButton({
                    val mn = minTxt.replace(',', '.').toDoubleOrNull()
                    val mx = maxTxt.replace(',', '.').toDoubleOrNull()
                    if (mn == null || mx == null || mn < -40 || mx > 125 || mn >= mx)
                        mensaje = "Rango inválido: entre -40 y 125 °C, y el mínimo menor que el máximo"
                    else ejecutar { api -> lectura = withContext(Dispatchers.IO) { api.cambiarRango(sesion, mn, mx) } }
                }, Modifier.fillMaxWidth(), enabled = !ocupado) { Text("Aplicar rango") }
            }
            TextButton({
                val api = ApiIntermediario(ip.trim())
                token = null; lectura = null; minTxt = ""; maxTxt = ""
                alcance.launch { runCatching { withContext(Dispatchers.IO) { api.logout(sesion) } } }
            }) { Text("Cerrar sesión") }
        }
        mensaje?.let { Text(it, color = Coral) }
    }
}

@Composable
private fun Panel(contenido: @Composable ColumnScope.() -> Unit) {
    Surface(color = Tarjeta, shape = RoundedCornerShape(22.dp), border = BorderStroke(1.dp, Color.White.copy(alpha = .13f)),
        modifier = Modifier.fillMaxWidth()) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp), content = contenido)
    }
}
