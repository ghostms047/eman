# Hardware risks to resolve before Phase 2/5

1. **VRAM.** A 14B model at Q4_K_M is roughly 9 GB of weights, more than the
   RTX 4060's 8 GB before context, STT or vision. Options: partial GPU offload
   (slower), a smaller quantisation (lower quality, Persian especially), or an
   8B model until a GPU upgrade. Benchmark before choosing.
2. **Galaxy S24 front camera module.** A bare phone camera module is unlikely to
   connect to a desktop motherboard. A USB (UVC) camera, or the whole phone as a
   webcam over USB, is the practical route.
3. **Smartwatch display.** A bare panel needs a matching driver board
   (often MIPI DSI or SPI). The exact panel model is needed.
4. **Battery and touch light.** A desktop CPU/GPU on battery needs a suitable
   power design; reading battery level and touch will likely need a
   microcontroller over USB serial. Lithium packs need proper protection circuitry.
