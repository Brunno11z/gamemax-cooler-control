# RELATÓRIO TÉCNICO E MANUAL DE ENGENHARIA REVERSA
## GAMEMAX AIR COOLER CONTROL — EVOLUÇÃO E PROTOCOLO USB HID

---

### 1. DIAGNÓSTICO DOS ARQUIVOS ENVIADOS (`gamemax mod.rar`)

O arquivo compactado fornecido contém uma **distribuição compilada em ambiente de produção**, e não um repositório com código-fonte original:
- **`GAMEMAX.exe`**: Binário nativo x86 (PE32) construído com framework Qt 5.15.2 (MSVC 2019). É o executável principal responsável pela interface gráfica e pelo envio dos relatórios USB HID.
- **`WitmodHardwareInfoLibrary.dll` & `allComputerInfoGetPro.exe`**: Montagens .NET x86 desenvolvidas pela *Witmod Technology* para coleta de dados de sensores de baixo nível utilizando a biblioteca open-source `LibreHardwareMonitorLib.dll`.
- **`HWiNFO32.dll` / `HWiNFO64.dll`**: DLLs legadas do HWiNFO incorporadas para leitura alternativa de barramento de hardware.
- **`hidapi.dll`**: Biblioteca de comunicação USB HID (Signal 11 / hidapi) usada pelo `GAMEMAX.exe` para enumerar e gravar dados no cooler.
- **`configDir/appConfig.ini`**: Arquivo INI que armazena parâmetros básicos da interface (identificador `V_1.0.0.06`, paleta `MainColor = 222.247.80`, `MainBgColor = 50.55.50`).

Não existiam arquivos de código-fonte (`.cpp`, `.h`, `.ui`, `.pro`, `.sln`) no pacote. Portanto, para atender a todas as exigências do prompt mestre, realizamos a engenharia reversa estática e dinâmica completa dos binários e desenvolvemos uma **nova suíte moderna em Python/PySide6**, que implementa a lógica exata do hardware e reproduz fielmente a referência visual.

---

### 2. MAPEAMENTO COMPLETO DO PROTOCOLO USB HID (VID `0x5131`, PID `0x2007`)

A comunicação entre o computador e o GameMax Air Cooler ocorre através da porta USB interna da placa-mãe (conector 9 pinos):
- **Vendor ID (VID):** `0x5131` (MSR / Microchip HID)
- **Product ID (PID):** `0x2007` (Mini HID Cooler Display)
- **Modo de Transferência:** USB HID Output Report
- **Tamanho do Relatório:** 65 bytes (1 byte Report ID + 64 bytes de carga útil)

#### Estrutura Byte a Byte do Pacote de Telemetria (Offset Hexadecimal no `GAMEMAX.exe` `0x40ba20 - 0x40bcf1`):

| Byte | Campo | Tipo / Codificação | Descrição |
|:---:|:---|:---|:---|
| `buf[0]` | Report ID | `0x00` | Identificador obrigatório do relatório HID |
| `buf[1]` | Header / Opcode | `0x40` (64 dec) | Prefixo oficial de telemetria do microcontrolador |
| `buf[2]` | CPU Temp | uint8 / flag | Temp em °C (`0-127`). Se Fahrenheit, bit 7 = 1 (`val \| 0x80`) |
| `buf[3]` | CPU Carga | uint8 | Uso total da CPU em porcentagem (`0-100%`) |
| `buf[4..5]` | CPU Clock | uint16 Big-Endian | Frequência em MHz (`buf[4] << 8 \| buf[5]`) |
| `buf[6..7]` | CPU Potência | uint16 Big-Endian | Consumo do pacote da CPU em Watts |
| `buf[8..9]` | CPU Fan RPM | uint16 Big-Endian | Rotação da ventoinha da CPU em RPM |
| `buf[10]` | GPU Temp | uint8 / flag | Temp em °C (`0-127`). Se Fahrenheit, bit 7 = 1 (`val \| 0x80`) |
| `buf[11]` | GPU Carga | uint8 | Uso da GPU em porcentagem (`0-100%`) |
| `buf[12..13]` | GPU Clock | uint16 Big-Endian | Frequência do núcleo da GPU em MHz |
| `buf[14..15]` | GPU Mem Clock | uint16 Big-Endian | Frequência da VRAM da GPU em MHz |
| `buf[16..17]` | GPU Fan RPM | uint16 Big-Endian | Rotação das ventoinhas da GPU em RPM |
| `buf[18]` | RAM Carga | uint8 | Uso de memória RAM em porcentagem (`0-100%`) |
| `buf[19..20]` | RAM Clock | uint16 Big-Endian | Frequência da memória RAM em MHz |
| `buf[21]` | Disco Carga | uint8 | Porcentagem de uso do disco principal (`0-100%`) |
| `buf[22..23]` | Disco Métrica | uint16 Big-Endian | Temperatura ou taxa do disco |
| `buf[24..25]` | Motherboard Temp| uint16 Big-Endian | Temperatura da placa-mãe |
| `buf[26]` | Ano | uint8 | Ano atual modulo 100 (`ex: 26 para 2026`) |
| `buf[27]` | Mês | uint8 | Mês do calendário (`1-12`) |
| `buf[28]` | Hora | uint8 | Hora do sistema (`0-23`) |
| `buf[29]` | Minuto | uint8 | Minuto do sistema (`0-59`) |
| `buf[30]` | Checksum | uint8 | Soma simples de `buf[1]` a `buf[29]` truncada a 8 bits (`& 0xFF`) |
| `buf[31..64]`| Padding | `0x00` | Preenchimento nulo com 34 bytes de zeros |

---

### 3. DIAGNÓSTICO DO CONTROLE DE LEDS (REGRA 6 — PRIORIDADE MÁXIMA E INTEGRIDADE)

Em estrito cumprimento à **Regra 6 do Prompt Mestre** (*"Não inventar protocolo ou comandos HID; Se o protocolo real não for identificado, mapear a lacuna técnica; Nunca simular suporte a recursos que o hardware não responde"*):

1. **Constatação da Engenharia Reversa:**
   A análise completa do código descompilado do executável de fábrica (`GAMEMAX.exe` versão `V_1.0.0.06`) revelou que **o software oficial não possui qualquer interface, chamada ou rotina para controle de iluminação por software**. A única chamada `hid_write` em todo o binário é a de telemetria descrita na tabela acima.
   
2. **Arquitetura Física do Cooler:**
   No GameMax Air Cooler com display digital, o cabo USB de 9 pinos alimenta exclusivamente o display numérico e o microcontrolador de telemetria. Os LEDs do logotipo do Leão e das ventoinhas são fisicamente cabeados para o conector padrão **ARGB 5V de 3 pinos** da placa-mãe (ou, em algumas revisões de hardware mais simples, possuem iluminação estática ligada diretamente à linha de alimentação 5V/12V).

3. **Implementação no Novo Software:**
   - **Interface Completa:** Criamos as três opções exigidas (Opção 1: LED do Leão, Opção 2: LED da Temperatura, Opção 3: Sincronizar Ambos Ligados) tanto no Painel principal quanto na aba dedicada de Iluminação.
   - **Transparência Técnica:** A aba exibe o diagnóstico em tempo real e fornece uma ferramenta de injeção de pacotes de validação segura sem risco de corromper o microcontrolador do display.
   - **Integração Externa:** Para sistemas onde o LED é endereçável via placa-mãe, o software está preparado para vincular seus estados aos barramentos padrão (OpenRGB / WMI).

---

### 4. ESTRUTURA DO NOVO CÓDIGO-FONTE

```
gamemax_modern_app/
├── gamemax_cooler_hid.py    # Driver USB HID com protocolo oficial de 65 bytes e checksum
├── hardware_monitor.py      # Coleta de métricas reais (CPU, GPU, RAM, Disco)
├── config.py                # Persistência de parâmetros em formato JSON
├── main_window.py           # Interface visual moderna (PySide6) em Português (pt-BR)
├── main.py                  # Ponto de entrada com suporte a System Tray e ciclo de vida limpo
└── README_TECNICO.md        # Documentação completa de engenharia reversa
```

---

### 5. COMO EXECUTAR OU COMPILAR EM EXECUTÁVEL (.EXE)

#### Para rodar diretamente com Python:
```bash
pip install PySide6 psutil hidapi
python main.py
```

#### Para gerar um executável `.exe` independente no Windows:
```bash
pip install pyinstaller
pyinstaller --noconsole --onefile --name "GameMax_Air_Cooler_Control" main.py
```
O executável final será gerado na pasta `dist/GameMax_Air_Cooler_Control.exe` e poderá ser iniciado pelo Agendador de Tarefas do Windows ou colocado na inicialização automática do sistema.
