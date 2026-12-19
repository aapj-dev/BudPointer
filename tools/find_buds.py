import winreg

def get_paired_bluetooth_devices():
    devices = []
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
                        except FileNotFoundError:
                            name = "Unknown Device"
                    
                    formatted_mac = ":".join([mac_str[j:j+2] for j in range(0, len(mac_str), 2)]).upper()
                    devices.append({"name": name, "mac": formatted_mac})
                    
                    i += 1
                except OSError:
                    break
    except Exception as e:
        print(f"Erro ao acessar registro do Windows: {e}")
    return devices

if __name__ == "__main__":
    print("Buscando dispositivos Bluetooth pareados no Windows...")
    devices = get_paired_bluetooth_devices()
    buds = []
    for d in devices:
        print(f"- {d['name']} [{d['mac']}]")
        if "buds" in d['name'].lower():
            buds.append(d)
            
    print("\n--- Resultados ---")
    if buds:
        print("Encontramos fones Galaxy Buds pareados:")
        for b in buds:
            print(f"Nome: {b['name']}")
            print(f"Endereço MAC: {b['mac']}")
    else:
        print("Nenhum Galaxy Buds encontrado nos dispositivos pareados.")
        print("Certifique-se de que os fones estão pareados com o Windows.")
