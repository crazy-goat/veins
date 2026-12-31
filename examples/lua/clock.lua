-- Wall clock: 12 red hour LEDs, 60 RGB LEDs, DS3231 clock, USB-C power.
board{name="clock", width=110, height=110, parts_side="back", front_names=false,
  about="Wall clock. 12 red hour lights, 60 RGB minute and second lights, real-time clock with battery backup, 5 V from a phone charger, two set buttons."}
text{text="1..12", x=55, y=55, r=24, size=3, side="front"}

for i, corner in ipairs{"top-left", "top-right", "bottom-left", "bottom-right"} do
  part("H"..i, "M3", {corner=corner, inset=5, side="both"})
end

local function lib(ref, name, value, o)
  o = o or {}
  o.from, o.value = "lib:"..name, value
  o.side = o.side or "back"
  part(ref, name, o)
end
lib("U1", "ATmega328P-P", "ATmega328P")
lib("U2", "DS3231M", "DS3231")
lib("Y1", "Crystal", "16MHz")
part("BT1", "CR2032-HOLDER", {from="file:parts/CR2032-HOLDER.part.json", value="CR2032", side="back"})

local function cap(ref, kind, value, pin, max)
  part(ref, kind, {value=value, side="back", near={pin=pin, max=max}})
end
cap("C1", "C-5.0", "100n", "U1.7", 8)
cap("C2", "C-5.0", "100n", "U2.2", 8)
cap("C3", "C-5.0", "22p", "U1.9", 8)
cap("C4", "C-5.0", "22p", "U1.10", 8)
cap("C5", "CP-6.3", "100u 16V", "J1.A9", 20)

local values = {[13]="4.7k", [14]="4.7k", [15]="10k", [16]="5.1k", [17]="5.1k"}
for i = 1, 17 do
  part("R"..i, "R-7.62", {value=values[i] or "330", side="back"})
end

circle("D", 12, "LED-5mm", {value="red", side="front", radius=34, cx=55, cy=55, start=60, turn=false, fixed=true})
circle("M", 60, "WS2812B-2020", {value="RGB", side="front", radius=46, cx=55, cy=55, turn=false, fixed=true})

for i, value in ipairs{"set", "advance"} do
  part("SW"..i, "Button-12mm", {value=value, side="back", edge="bottom"})
end
lib("J1", "USB_C_Receptacle_PowerOnly_6P", "5V in", {edge="bottom", x=43, y=107.5, fixed=true})
part("J2", "PinHeader-1x6", {value="ISP", side="back", edge="left"})

-- connections
local hour_numbers = {2, 3, 4, 5, 6, 11, 12, 13, 14, 15, 16, 23}
for h = 1, 12 do
  net("HOUR"..h, {"U1."..hour_numbers[h], "R"..h..".1"})
  net("HOUR"..h.."_A", {"R"..h..".2", "D"..h..".A"})
end

local vcc = {"U1.VCC", "U1.AVCC", "U2.VCC", "C1.1", "C2.1", "C5.1", "R13.1", "R14.1", "R15.1",
  "J1.VBUS", "J2.2", "M1-M60.VDD"}
net("VCC", vcc, {track="power"})

local gnd = {"U1.GND", "U2.5", "U2.6", "U2.7", "U2.8", "U2.9", "U2.10", "U2.11", "U2.12", "U2.13",
  "C1.2", "C2.2", "C3.2", "C4.2", "C5.2", "R16.2", "R17.2",
  "J1.GND", "J1.S1", "J2.6", "BT1.2", "SW1.2", "SW2.2", "M1-M60.VSS"}
for h = 1, 12 do gnd[#gnd+1] = "D"..h..".K" end
net("GND", gnd, {track="ground"})

net("VBAT", {"U2.VBAT", "BT1.1"}, {track="power"})
net("SDA", {"U1.27", "U2.SDA", "R13.2"})
net("SCL", {"U1.28", "U2.SCL", "R14.2"})
net("RESET", {"U1.1", "R15.2", "J2.5"})
net("BTN1", {"U1.24", "SW1.1"})
net("BTN2", {"U1.25", "SW2.1"})
net("LED_DATA", {"U1.26", "M1.DIN"})
chain("M", 1, 60, "DOUT", "DIN", {net="CHAIN"})
net("XTAL1", {"U1.9", "Y1.1", "C3.1"})
net("XTAL2", {"U1.10", "Y1.2", "C4.1"})
net("CC1", {"J1.CC1", "R16.1"})
net("CC2", {"J1.CC2", "R17.1"})
net("ISP_MISO", {"J2.1", "U1.18"})
net("ISP_SCK", {"J2.3", "U1.19"})
net("ISP_MOSI", {"J2.4", "U1.17"})
nc{"U1.21", "U2.1", "U2.3", "U2.4", "M60.1"}

-- What the copper must do: veins test
test{id="no-short-power", kind="open", a="net VCC", b="net GND", when="before_power",
  why="A short at the USB plug overloads the charger", if_wrong="Look for solder between the pins of J1"}
test{id="usb-to-light", kind="connected", a="J1.VBUS", b="M1.VDD", when="before_power",
  why="The power reaches the first light", if_wrong="Solder J1 again"}
