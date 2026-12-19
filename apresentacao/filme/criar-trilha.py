"""Trilha original determinística. Python padrão; nenhum arquivo de terceiros."""
import math, struct, wave
from pathlib import Path

RATE, SECONDS = 24000, 26
out = Path(__file__).resolve().parent / "assets" / "trilha-original.wav"
chords = [(55.0,82.4069,130.8128), (51.9131,77.7817,123.4708), (43.6535,65.4064,103.8262), (55.0,82.4069,130.8128)]
with wave.open(str(out), "wb") as w:
    w.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
    block = bytearray()
    for i in range(RATE*SECONDS):
        t=i/RATE
        fade=min(t/1.5,1,max(0,(SECONDS-t)/2.7))
        chord=chords[min(int(t/6.5),3)]
        left=right=0.0
        for j,f in enumerate(chord):
            env=.5+.5*math.sin(t*.35+j)**2
            left+=.042*env*(math.sin(2*math.pi*f*t)+.28*math.sin(2*math.pi*(f*2.001)*t))
            right+=.042*env*(math.sin(2*math.pi*(f*1.001)*t)+.28*math.sin(2*math.pi*f*2*t))
        phase=t%0.75
        pulse=.09*math.exp(-phase*17)*math.sin(2*math.pi*(43*t+1.2*math.exp(-phase*10)))
        shimmer=.012*math.sin(2*math.pi*659.255*t)*(max(0,math.sin(t*math.pi/3))**8)
        left=(left+pulse+shimmer)*fade
        right=(right+pulse-shimmer)*fade
        block.extend(struct.pack("<hh",int(32767*left),int(32767*right)))
    w.writeframes(block)
print(out)
