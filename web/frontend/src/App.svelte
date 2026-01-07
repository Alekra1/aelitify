<script>
  import Uploader from "./lib/components/Uploader.svelte";
  import Controls from "./lib/components/Controls.svelte";
  import Viewer from "./lib/components/Viewer.svelte";
  import { onMount } from "svelte";

  let file = null;
  let previewUrl = null;
  let frames = [];
  let style = "ascii";
  let fps = 30;
  let isPlaying = false;
  let isLoading = false;
  let currentFrameIndex = 0;
  let frameInterval;

  async function handleMorph(options) {
    if (!file) return;

    isLoading = true;
    frames = [];

    const formData = new FormData();
    formData.append("file", file);
    formData.append("style", "pixel"); // Force pixel
    formData.append("fps", String(options.fps));
    formData.append("frames_count", String(options.frames));
    formData.append("width", "100"); // unused for pixel
    formData.append("keep_colors", "false");

    try {
      const res = await fetch("/api/morph", {
        method: "POST",
        body: formData,
      });
      const data = await res.json();

      frames = data.frames;
      style = data.style;
      fps = data.fps;

      // Auto start
      startAnimation();
    } catch (e) {
      console.error(e);
      alert("Error transforming image");
    } finally {
      isLoading = false;
    }
  }

  function handleFileSelect(selectedFile) {
    file = selectedFile;
    previewUrl = URL.createObjectURL(file);
    //Reset
    frames = [];
    stopAnimation();
  }

  function startAnimation() {
    stopAnimation();
    if (frames.length === 0) return;

    currentFrameIndex = 0;
    isPlaying = true;

    frameInterval = setInterval(() => {
      currentFrameIndex++;
      if (currentFrameIndex >= frames.length) {
        // Stop or loop? User asked for replay button.
        // Let's stop at end
        stopAnimation();
        currentFrameIndex = frames.length - 1;
      }
    }, 1000 / fps);
  }

  function stopAnimation() {
    isPlaying = false;
    if (frameInterval) clearInterval(frameInterval);
  }

  function replay() {
    startAnimation();
  }
</script>

<main class="min-h-screen bg-gray-900 text-gray-100 p-8 font-mono">
  <div class="max-w-6xl mx-auto">
    <header class="mb-12 text-center">
      <h1
        class="text-4xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-green-400 to-blue-500 mb-2"
      >
        Aelitify
      </h1>
      <p class="text-gray-400">Transform photos into Aelita's portrait</p>
    </header>

    <div class="grid grid-cols-1 lg:grid-cols-3 gap-8">
      <!-- Controls Column -->
      <div class="space-y-6">
        <Uploader on:select={(e) => handleFileSelect(e.detail)} {previewUrl} />

        <Controls
          on:morph={(e) => handleMorph(e.detail)}
          disabled={!file || isLoading}
          {isLoading}
        />
      </div>

      <!-- Viewer Column -->
      <div
        class="lg:col-span-2 bg-gray-800 rounded-xl p-6 shadow-xl border border-gray-700 min-h-[500px] flex flex-col"
      >
        <div
          class="flex-1 flex items-center justify-center overflow-hidden bg-black rounded-lg mb-4 relative"
        >
          {#if frames.length > 0}
            <Viewer {frames} {currentFrameIndex} />
          {:else if previewUrl}
            <img
              src={previewUrl}
              alt="Preview"
              class="max-w-full max-h-[500px] object-contain opacity-50"
            />
            <div class="absolute inset-0 flex items-center justify-center">
              <span class="bg-black/50 px-4 py-2 rounded text-gray-300"
                >Preview</span
              >
            </div>
          {:else}
            <p class="text-gray-500">Upload an image to start</p>
          {/if}

          {#if isLoading}
            <div
              class="absolute inset-0 bg-black/70 flex items-center justify-center z-10"
            >
              <div
                class="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-green-500"
              ></div>
            </div>
          {/if}
        </div>

        <!-- Playback Controls -->
        <div class="flex justify-between items-center h-12">
          {#if frames.length > 0}
            <div class="flex gap-4">
              <button
                on:click={replay}
                class="px-6 py-2 bg-green-600 hover:bg-green-500 rounded font-semibold transition-colors flex items-center gap-2"
              >
                <span class="text-xl">↻</span> Replay
              </button>
            </div>

            <div class="text-gray-400 text-sm">
              Frame {currentFrameIndex + 1} / {frames.length}
            </div>
          {/if}
        </div>
      </div>
    </div>

    <!-- Version Footer -->
    <footer class="mt-12 text-center text-gray-600 text-sm">
      v1.4
    </footer>
  </div>
</main>
