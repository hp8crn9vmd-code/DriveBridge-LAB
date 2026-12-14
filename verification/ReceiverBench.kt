// SPDX-License-Identifier: GPL-3.0-or-later
// Based on the two pinned SDKs' ReceiverTest and WirelessTest. Synthetic peers only.
package bench

import com.headswap.desk.lab.*
import com.headswap.desk.lab.Stream
import carlife.phone.protocol.DeviceInfo
import carlife.phone.session.SessionConfig
import carlife.phone.transport.LanIface
import carlife.phone.sdk.Mode as LifeMode
import carlinkpro.sdk.Mode as LinkMode
import carlinkpro.*
import java.net.*
import java.io.File
import java.util.concurrent.*
import java.security.KeyPairGenerator
import javax.crypto.KeyGenerator
import kotlin.concurrent.thread
import org.aionlink.wifi.ExperimentalAuthExchangeTest

private val data = File(checkNotNull(System.getProperty("bench.root")))
private val frame = data.resolve("source.h264").readBytes()
private val pcm = data.resolve("tone.pcm").readBytes().copyOf(1920)
private val adts = data.resolve("tone.aac").readBytes().let {
    val length = ((it[3].toInt() and 3) shl 11) or ((it[4].toInt() and 255) shl 3) or ((it[5].toInt() and 224) ushr 5)
    it.copyOfRange(0, length)
}
private class Events : Observer {
    val streams = LinkedBlockingQueue<Stream>()
    val touches = LinkedBlockingQueue<Input>()
    val events = CopyOnWriteArrayList<String>()
    override fun stream(value: Stream) { streams.add(value) }
    override fun event(phase: String, attempt: Int, elapsed: Long, reason: String?) {
        events += listOfNotNull(phase,reason).joinToString("/")
    }
    override fun touch(value: Input) { touches.add(value) }
    override fun key(code: Int, action: Int?) {}
    override fun idr() {}
    fun ready() = checkNotNull(streams.poll(6, TimeUnit.SECONDS)) { events.toString() }
    fun retired(output: Stream) {
        check(!output.active && !output.video(frame, 0L, true))
        check(events.last().startsWith("CLOSED/"))
    }
}
private fun decode(file: File): String {
    val proc = ProcessBuilder("ffmpeg","-v","error","-xerror","-i",file.path,"-frames:v","1","-f","hash","-hash","sha256","-")
        .redirectError(ProcessBuilder.Redirect.INHERIT).start()
    val result = proc.inputStream.bufferedReader().readText().trim()
    check(proc.waitFor() == 0 && result.startsWith("SHA256="))
    return result
}
private fun life(mode: LifeMode) {
    val folder = data.resolve("life-" + mode).apply { mkdirs() }
    val port = ServerSocket(0, 1, loop).use { it.localPort }
    val wifi = mode == LifeMode.WIRELESS
    val routes = carlife.phone.sdk.Routes(SessionConfig(DeviceInfo(brand="test",model="simulator",sdk="35",sdkInt=35)))
    val endpoint = when (mode) {
        LifeMode.WIRELESS -> routes.wireless(LanIface("test", loop, 8, loop)) { it == loop }
        LifeMode.USB_ONLY -> routes.endpoint(mode) { run ->
            val socket = run.tunnel(port)
            carlife.phone.transport.StreamTransport(socket.getInputStream(),socket.getOutputStream(),closeAction={socket.close()})
        }
        else -> routes.debug(mode,port)
    }
    val flags = if (wifi) arrayOf("--discover","--bind-ip","127.0.0.1","--discover-timeout","5") else emptyArray()
    val summary = folder.resolve("result.json")
    val log = folder.resolve("peer.log")
    val p = ProcessBuilder("python3","-u",System.getProperty("bench.life"),"--host","127.0.0.1","--port",port.toString(),
        "--transport",if(wifi)"tcp6" else "stream","--duration","2.5","--size","1280x720",
        *flags,"--touch-test","--touch-delay","0.1","--out",folder.path,"--summary-json",summary.path)
        .redirectErrorStream(true).redirectOutput(log).start()
    try {
        val ready = if(wifi) "waiting for beacon" else "listening on"
        val end = System.nanoTime()+4_000_000_000
        while (p.isAlive && !log.readText().contains(ready) && System.nanoTime()<end) Thread.sleep(10)
        val observer = Events()
        LifePort(endpoint,observer,0).use { session ->
            session.start()
            val out = observer.ready()
            check(out.format.width == 1280 && out.format.sound == Sound.PCM16_LE)
            repeat(50) { i ->
                out.video(frame,i*33333L,true)
                out.audio(pcm,i*33333L)
                Thread.sleep(33)
            }
            check(p.waitFor(5,TimeUnit.SECONDS) && p.exitValue()==0)
            check(session.awaitClosed(3000))
            observer.retired(out)
            val result = summary.readText()
            check("AUTH OK" in result && "0x00030006" in result && out.audioCount.get()>0)
            check(decode(data.resolve("source.h264")) == decode(folder.resolve("carlife_video.h264")))
            check(mapTouch(observer.touches.remove(),out.format)?.isNotEmpty()==true)
            check("callbackErrors=0" in session.summary())
            println("PASS CarLife " + mode + " synthetic auth, matching decoded first frame, PCM, touch, close")
        }
    } finally { p.destroyForcibly().waitFor() }
}
private fun linkMux() {
    val dir = data.resolve("mux").apply { mkdirs() }
    val aes = KeyGenerator.getInstance("AES").apply { init(256) }.generateKey()
    val pair = KeyPairGenerator.getInstance("EC").apply { initialize(256) }.generateKeyPair()
    listOf(LinkMode.USB_ONLY, LinkMode.USB_DEBUGGING, LinkMode.WIRELESS_DEBUGGING).forEachIndexed { n,mode ->
        val auth = if(n==0) Authorization.PAIR else Authorization.RESUME_USB
        val store = TrustedDevices(dir.resolve("trust").toPath(),aes)
        val routes = carlinkpro.sdk.Routes({ route ->
            store.authorize("receiver",route) { request ->
                check(request.authorization == auth)
                Provision(pair,"test-only".toByteArray(),"test-phone",
                    if(n==0) "TESTONLY".toByteArray() else null,System.currentTimeMillis()+30000)
            }
        })
        val process = ProcessBuilder(System.getProperty("bench.link"),auth.name,"DEFAULT").directory(dir)
            .redirectError(dir.resolve("peer.log")).start()
        try {
            ServerSocket(0,1,loop).use { server ->
                server.soTimeout=4000
                val endpoint = if(n==0) routes.endpoint(mode) { UsbRoute(process.inputStream,process.outputStream) }
                    else routes.debug(mode,server.localPort)
                val observer = Events()
                LinkPort(endpoint,observer,0).use { session ->
                    session.start()
                    if(n!=0) {
                        val bridge = server.accept()
                        thread(isDaemon=true) { runCatching {
                            val buffer=ByteArray(8192)
                            while(true) {
                                val length=bridge.getInputStream().read(buffer)
                                if(length<0) break
                                process.outputStream.write(buffer,0,length)
                                process.outputStream.flush()
                            }
                        } }
                        thread(isDaemon=true) { bridge.use { runCatching { process.inputStream.copyTo(it.getOutputStream()) } } }
                    }
                    val out = observer.ready()
                    check(out.format.sound == Sound.AAC_ADTS)
                    repeat(6) { i ->
                        if(i==0) check(out.video(frame,0,true))
                        out.audio(adts,i*21333L)
                    }
                    check(process.waitFor(6,TimeUnit.SECONDS) && process.exitValue()==0)
                    check(session.awaitClosed(3000) && "callbackErrors=0" in session.summary())
                    observer.retired(out)
                    println("PASS ICCOA " + mode + " " + auth + " C peer, RTSP PLAY, video PES and ADTS")
                }
            }
        } finally { process.destroyForcibly().waitFor() }
    }
}
private fun wireless() {
    ServerSocket().apply { reuseAddress=true; soTimeout=6000; bind(InetSocketAddress(loop,57209)) }.use { auth ->
        val endpoint = carlinkpro.sdk.Routes({ grant() }).wireless(loop)
        val denied = Events()
        LinkPort(endpoint,denied,2).use { session ->
            session.start()
            auth.accept().use { ExperimentalAuthExchangeTest().peer(it,true) }
            check(session.awaitClosed(3000) && denied.events.last()=="CLOSED/REJECTED")
            check(denied.events.none { it.startsWith("RETRYING") } && denied.streams.isEmpty())
        }
        val observer = Events()
        LinkPort(endpoint,observer,1).use { session ->
            session.start()
            repeat(2) { n ->
                auth.accept().use { ExperimentalAuthExchangeTest().peer(it,false) }
                Socket(loop,57219).use { control ->
                    control.soTimeout=3000
                    check(control.getInputStream().read()>=0)
                    if(n==0) return@repeat
                    DatagramSocket(0,loop).use { udp ->
                        Socket(loop,7236).use { sink ->
                            udp.soTimeout=3000
                            play(sink,udp.localPort,"UDP")
                            val output=observer.ready()
                            check(output.video(frame,0,true))
                            val packet=DatagramPacket(ByteArray(2048),2048)
                            udp.receive(packet)
                            check(packet.data[12].toInt()==0x47)
                            Socket(loop,4321).use { client ->
                                client.getOutputStream().write("""{"type":1,"action":0,"count":1,"trackID0":3,"x0":245,"y0":96}""".toByteArray())
                                val event=checkNotNull(observer.touches.poll(3,TimeUnit.SECONDS))
                                check(mapTouch(event,output.format)==listOf(Pointer(3,245,96)))
                            }
                            session.close()
                            check(session.awaitClosed(3000))
                            check(observer.events.count { it.startsWith("RETRYING/LOST") } == 1)
                            observer.retired(output)
                        }
                    }
                }
            }
        }
        println("PASS ICCOA native IP, proof rejection, single reconnect, RTP/TS and touch")
    }
}
fun main() {
    LifeMode.entries.forEach(::life)
    linkMux()
    wireless()
}
