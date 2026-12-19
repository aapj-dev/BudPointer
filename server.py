import struct
import math
import json
import uuid
import winreg
import asyncio
from websockets.server import serve
from pynput.mouse import Controller as MouseController
from pynput.keyboard import Controller as KeyboardController, Key, Listener as KeyboardListener
from winrt.windows.devices.bluetooth.rfcomm import RfcommDeviceService, RfcommServiceId
from winrt.windows.networking.sockets import StreamSocket
from winrt.windows.devices.enumeration import DeviceInformation
from winrt.windows.storage.streams import DataWriter, DataReader, InputStreamOptions

# --- CONTROLES DO SISTEMA (PYNPUT) ---
mouse = MouseController()
keyboard = KeyboardController()

# --- CONFIGURAÇÃO E DESCOBERTA BLUETOOTH ---
def get_paired_buds_mac():
    try:
        key_path = r"SYSTEM\CurrentControlSet\Services\BTHPORT\Parameters\Devices"
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path) as key:
            i = 0
            while True:
                try:
                    mac_str = winreg.EnumKey(key, i)
                    device_key_path = f"{key_path}\\{mac_str}"
                    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, device_key_path) as dev_key:
                        try:
                            name_bytes, _ = winreg.QueryValueEx(dev_key, "Name")
                            name = name_bytes.decode('utf-8', errors='ignore').strip('\x00')
                            if "buds" in name.lower():
                                formatted_mac = ":".join([mac_str[j:j+2] for j in range(0, len(mac_str), 2)]).upper()
                                return formatted_mac, name
                        except FileNotFoundError:
                            pass
                    i += 1
                except OSError:
                    break
    except Exception as e:
        print(f"Erro ao ler registro do Windows: {e}")
    return None, None

# --- CÁLCULO DE CHECKSUM CRC16-CCITT ---
Crc16Tab = [
    0, 4129, 8258, 12387, 16516, 20645, 24774, 28903, 33032, 37161, 41290,
    45419, 49548, 53677, 57806, 61935, 4657, 528, 12915, 8786, 21173, 17044, 29431, 25302,
    37689, 33560, 45947, 41818, 54205, 50076, 62463, 58334, 9314, 13379, 1056, 5121, 25830,
    29895, 17572, 21637, 42346, 46411, 34088, 38153, 58862, 62927, 50604, 54669, 13907,
    9842, 5649, 1584, 30423, 26358, 22165, 18100, 46939, 42874, 38681, 34616, 63455, 59390,
    55197, 51132, 18628, 22757, 26758, 30887, 2112, 6241, 10242, 14371, 51660, 55789,
    59790, 63919, 35144, 39273, 43274, 47403, 23285, 19156, 31415, 27286, 6769, 2640,
    14899, 10770, 56317, 52188, 64447, 60318, 39801, 35672, 47931, 43802, 27814, 31879,
    19684, 23749, 11298, 15363, 3168, 7233, 60846, 64911, 52716, 56781, 44330, 48395,
    36200, 40265, 32407, 28342, 24277, 20212, 15891, 11826, 7761, 3696, 65439, 61374,
    57309, 53244, 48923, 44858, 40793, 36728, 37256, 33193, 45514, 41451, 53516, 49453,
    61774, 57711, 4224, 161, 12482, 8419, 20484, 16421, 28742, 24679, 33721, 37784, 41979,
    46042, 49981, 54044, 58239, 62302, 689, 4752, 8947, 13010, 16949, 21012, 25207, 29270,
    46570, 42443, 38312, 34185, 62830, 58703, 54572, 50445, 13538, 9411, 5280, 1153, 29798,
    25671, 21540, 17413, 42971, 47098, 34713, 38840, 59231, 63358, 50973, 55100, 9939,
    14066, 1681, 5808, 26199, 30326, 17941, 22068, 55628, 51565, 63758, 59695, 39368,
    35305, 47498, 43435, 22596, 18533, 30726, 26663, 6336, 2273, 14466, 10403, 52093,
    56156, 60223, 64286, 35833, 39896, 43963, 48026, 19061, 23124, 27191, 31254, 2801,
    6864, 10931, 14994, 64814, 60687, 56684, 52557, 48554, 44427, 40424, 36297, 31782,
    27655, 23652, 19525, 15522, 11395, 7392, 3265, 61215, 65342, 53085, 57212, 44955,
    49082, 36825, 40952, 28183, 32310, 20053, 24180, 11923, 16050, 3793, 7920
]

def crc16_ccitt(data):
    i2 = 0
    for byte in data:
        out = Crc16Tab[((i2 >> 8) ^ byte) & 255]
        i2 = out ^ (i2 << 8)
    return 65535 & i2

# --- CONVERSÃO MATEMÁTICA ---
def quaternion_to_euler(x, y, z, w):
    ysqr = y * y
    t0 = +2.0 * (w * x + y * z)
    t1 = +1.0 - 2.0 * (x * x + ysqr)
    roll = math.degrees(math.atan2(t0, t1))

    t2 = +2.0 * (w * y - z * x)
    t2 = max(-1.0, min(1.0, t2))
    pitch = math.degrees(math.asin(t2))

    t3 = +2.0 * (w * z + x * y)
    t4 = +1.0 - 2.0 * (ysqr + z * z)
    yaw = math.degrees(math.atan2(t3, t4))
    return roll, pitch, yaw

# --- ESTADO GLOBAL ---
running = True
laser_active = False

# Configurações dinâmicas recebidas do painel
settings = {
    "mode": "hand",
    "sensX": 15,
    "sensY": 15,
    "filter": "both"
}

# Dados puros para telemetria web
latest_telemetry = {
    "side": "-",
    "laser_active": False
}

connected_clients = set()

# --- HOOK DE TECLADO MULTIMÍDIA E ATALHO DO LASER ---
def on_press(key):
    global laser_active
    
    # Alternar Laser com F12
    if key == Key.f12:
        laser_active = not laser_active
        latest_telemetry["laser_active"] = laser_active
        print(f"Laser {'ATIVADO' if laser_active else 'DESATIVADO'}")
    
    # Capturar Play/Pause (1 toque no fone) = Avançar Slide
    elif key == Key.media_play_pause:
        print("Toque Detectado: Avançando slide (Seta Direita)")
        keyboard.press(Key.right)
        keyboard.release(Key.right)
        
    # Capturar Next Track (2 toques no fone) = Voltar Slide
    elif key == Key.media_next:
        print("Duplo Toque Detectado: Voltando slide (Seta Esquerda)")
        keyboard.press(Key.left)
        keyboard.release(Key.left)
        
    # Capturar Prev Track (3 toques no fone) - Opcional, vamos mapear para B (Tela preta) no PPT
    elif key == Key.media_previous:
        print("Triplo Toque Detectado: Tela preta (B)")
        keyboard.press('b')
        keyboard.release('b')

keyboard_listener = KeyboardListener(on_press=on_press)
keyboard_listener.start()

# --- PROTOCOLO DE PACOTES GALAXY BUDS ---
MSG_SOM_MARKER = 0xFD
MSG_EOM_MARKER = 0xDD
MSG_SPATIAL_AUDIO_ENABLE = 124
MSG_SPATIAL_AUDIO_DATA = 194
MSG_SPATIAL_AUDIO_CONTROL = 195

def build_packet(msg_id, payload):
    payload_len = len(payload)
    size = 1 + payload_len + 2
    b = bytearray(size + 4)
    b[0] = MSG_SOM_MARKER
    b[1] = size
    b[2] = 0
    b[3] = msg_id
    b[4:4+payload_len] = payload
    
    crc_data = bytearray(size - 2)
    crc_data[0] = msg_id
    crc_data[1:1+payload_len] = payload
    
    crc16 = crc16_ccitt(crc_data)
    b[payload_len + 4] = crc16 & 255
    b[payload_len + 5] = (crc16 >> 8) & 255
    b[payload_len + 6] = MSG_EOM_MARKER
    return bytes(b)

# --- LÓGICA DE MOVIMENTO DO MOUSE (AIR MOUSE) ---
last_pitch = None
last_yaw = None

def process_movement(pitch, yaw):
    global last_pitch, last_yaw
    
    if not laser_active:
        last_pitch = None
        last_yaw = None
        return
        
    # Inicializa referencial
    if last_pitch is None:
        last_pitch = pitch
        last_yaw = yaw
        return
        
    # Calcula delta (diferença desde a última leitura)
    delta_pitch = pitch - last_pitch
    delta_yaw = yaw - last_yaw
    
    # Tratamento de salto de 360 graus (-180 para 180)
    if delta_yaw > 180: delta_yaw -= 360
    elif delta_yaw < -180: delta_yaw += 360
    if delta_pitch > 180: delta_pitch -= 360
    elif delta_pitch < -180: delta_pitch += 360
    
    # Aplica Sensibilidade
    sens_x = settings["sensX"]
    sens_y = settings["sensY"]
    mode = settings["mode"]
    
    move_x = 0
    move_y = 0
    
    # Mapeamento dinâmico baseado no modo de uso
    if mode == "head":
        # Na cabeça:
        # Virar cabeça pros lados (Yaw) = Mouse X
        # Virar cabeça pra cima/baixo (Pitch) = Mouse Y
        move_x = -delta_yaw * sens_x
        move_y = -delta_pitch * sens_y
    else:
        # Na mão (Controle remoto):
        # Apontando o fone para frente:
        move_x = delta_yaw * sens_x
        move_y = -delta_pitch * sens_y

    # Zona Morta (ignora movimentos muito sutis como tremor da mão)
    if abs(move_x) < 1.0: move_x = 0
    if abs(move_y) < 1.0: move_y = 0
    
    if move_x != 0 or move_y != 0:
        mouse.move(int(move_x), int(move_y))
        
    last_pitch = pitch
    last_yaw = yaw

# --- TAREFA BLUETOOTH ---
async def bluetooth_task(mac):
    global running, latest_telemetry
    
    print(f"[Bluetooth] Procurando pelo serviço SPP do GEARMANAGER...")
    service_uuid = uuid.UUID("2e73a4ad-332d-41fc-90e2-16bef06523f2")
    rfcomm_id = RfcommServiceId.from_uuid(service_uuid)
    selector = RfcommDeviceService.get_device_selector(rfcomm_id)
    
    devices = await DeviceInformation.find_all_async_aqs_filter(selector)
    if not devices:
        print("[Bluetooth] Erro: Nenhum dispositivo encontrado.")
        running = False
        return
        
    target = None
    mac_clean = mac.replace(":", "").lower()
    for dev in devices:
        if mac_clean in dev.id.lower():
            target = dev
            break
            
    if target is None:
        target = devices[0]
        
    print(f"[Bluetooth] Conectando a: {target.name}")
    
    try:
        service = await RfcommDeviceService.from_id_async(target.id)
    except Exception as e:
        print(f"[Bluetooth] Erro: {e}")
        running = False
        return
        
    if service is None:
        print("[Bluetooth] Acesso negado.")
        running = False
        return
        
    sock = StreamSocket()
    try:
        await sock.connect_async(service.connection_host_name, service.connection_service_name)
        print("[Bluetooth] Conectado! Mova o fone/cabeça. Aperte F12 para ligar o Mouse.")
    except Exception as e:
        print(f"[Bluetooth] Falha ao abrir socket: {e}")
        running = False
        return

    writer = DataWriter(sock.output_stream)
    reader = DataReader(sock.input_stream)
    reader.input_stream_options = InputStreamOptions.PARTIAL

    writer.write_bytes(build_packet(MSG_SPATIAL_AUDIO_ENABLE, bytes([1])))
    writer.write_bytes(build_packet(MSG_SPATIAL_AUDIO_CONTROL, bytes([0])))
    await writer.store_async()

    async def keep_alive_loop():
        while running:
            await asyncio.sleep(2.0)
            try:
                writer.write_bytes(build_packet(MSG_SPATIAL_AUDIO_CONTROL, bytes([4])))
                await writer.store_async()
            except Exception:
                break

    ka_task = asyncio.create_task(keep_alive_loop())
    rx_buffer = bytearray()

    try:
        while running:
            await reader.load_async(1024)
            resp_len = reader.unconsumed_buffer_length
            if resp_len > 0:
                new_data = bytearray(resp_len)
                reader.read_bytes(new_data)
                rx_buffer.extend(new_data)
                
                while len(rx_buffer) >= 2:
                    if rx_buffer[0] != MSG_SOM_MARKER:
                        rx_buffer.pop(0)
                        continue
                        
                    size = rx_buffer[1]
                    total_packet_len = size + 4
                    
                    if len(rx_buffer) < total_packet_len:
                        break
                        
                    if rx_buffer[total_packet_len - 1] != MSG_EOM_MARKER:
                        rx_buffer.pop(0)
                        continue
                        
                    msg_id = rx_buffer[3]
                    if msg_id == MSG_SPATIAL_AUDIO_DATA:
                        event = rx_buffer[4]
                        if event == 32: # DID_BUDGRV
                            payload = rx_buffer[5:total_packet_len-3]
                            if len(payload) >= 9:
                                side = payload[8]
                                
                                # Verifica filtro de fone (se é 'both', '0' ou '1')
                                filter_val = settings["filter"]
                                if filter_val == "both" or str(side) == filter_val:
                                    q = struct.unpack('<hhhh', payload[:8])
                                    
                                    raw_x = q[0] / 10000.0
                                    raw_y = q[1] / 10000.0
                                    raw_z = q[2] / 10000.0
                                    raw_w = q[3] / 10000.0
                                    
                                    _, pitch, yaw = quaternion_to_euler(raw_x, raw_y, raw_z, raw_w)
                                    
                                    # Processa movimento do mouse
                                    process_movement(pitch, yaw)
                                    
                                    latest_telemetry["side"] = str(side)
                                
                    rx_buffer = rx_buffer[total_packet_len:]
    except Exception as e:
        print(f"[Bluetooth] Desconectado: {e}")
    finally:
        print("[Bluetooth] Encerrando...")
        try:
            writer.write_bytes(build_packet(MSG_SPATIAL_AUDIO_CONTROL, bytes([1])))
            writer.write_bytes(build_packet(MSG_SPATIAL_AUDIO_ENABLE, bytes([0])))
            await writer.store_async()
            sock.close()
        except Exception:
            pass
        running = False
        ka_task.cancel()

# --- SERVIDOR WEBSOCKET (PAINEL DE GESTÃO) ---
async def websocket_handler(websocket):
    connected_clients.add(websocket)
    try:
        async for message in websocket:
            data = json.loads(message)
            if data.get("type") == "settings":
                settings["mode"] = data.get("mode", "hand")
                settings["sensX"] = data.get("sensX", 15)
                settings["sensY"] = data.get("sensY", 15)
                settings["filter"] = data.get("filter", "both")
                # Reseta a referência ao mudar de modo/fone
                global last_pitch
                last_pitch = None
    except Exception:
        pass
    finally:
        connected_clients.remove(websocket)

async def telemetry_loop():
    while running:
        if connected_clients:
            msg = json.dumps({
                "type": "telemetry",
                "side": latest_telemetry["side"],
                "laser_active": laser_active
            })
            for ws in list(connected_clients):
                try:
                    await ws.send(msg)
                except Exception:
                    pass
        await asyncio.sleep(0.1) # 10Hz para telemetria web, mouse é controlado sem delay

async def ws_main():
    async with serve(websocket_handler, "127.0.0.1", 8765):
        print("[WebSocket] Servidor do Painel rodando em ws://localhost:8765")
        await telemetry_loop()

async def main_async():
    global running
    print("=== BudPointer Presenter ===")
    mac, name = get_paired_buds_mac()
    if not mac:
        print("Erro: Nenhum Galaxy Buds pareado foi encontrado no registro do Windows.")
        return
        
    print(f"Dispositivo: {name} [{mac}]")
    
    await asyncio.gather(
        bluetooth_task(mac),
        ws_main()
    )

if __name__ == "__main__":
    try:
        asyncio.run(main_async())
    except KeyboardInterrupt:
        print("Encerrando servidor...")
        running = False
