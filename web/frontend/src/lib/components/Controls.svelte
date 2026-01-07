<script>
  import { createEventDispatcher } from "svelte";

  export let disabled = false;
  export let isLoading = false;

  const dispatch = createEventDispatcher();

  let style = "pixel";
  let fps = 30;
  let frames = 150;
  let keepColors = false;

  function handleSubmit() {
    dispatch("morph", { style, fps, frames, keepColors });
  }
</script>

<div class="bg-gray-800 rounded-xl p-6 border border-gray-700 space-y-6">
  <h2 class="text-xl font-semibold text-gray-200">Settings</h2>

  <div class="space-y-4">
    <!-- Style Selection -->
    <div>
      <h3 class="text-sm text-gray-400 mb-2">Style</h3>
      <div class="bg-gray-900 p-2 rounded-lg text-center">
        <span class="text-green-400 font-semibold">Pixel Morph</span>
      </div>
    </div>

    <!-- Sliders -->
    <div>
      <div class="flex justify-between mb-1">
        <label for="duration-slider" class="text-sm text-gray-400"
          >Duration (Frames)</label
        >
        <span class="text-sm text-gray-300">{frames}</span>
      </div>
      <input
        id="duration-slider"
        type="range"
        min="10"
        max="150"
        step="10"
        bind:value={frames}
        class="w-full accent-green-500"
      />
    </div>

    <div>
      <div class="flex justify-between mb-1">
        <label for="speed-slider" class="text-sm text-gray-400"
          >Speed (FPS)</label
        >
        <span class="text-sm text-gray-300">{fps}</span>
      </div>
      <input
        id="speed-slider"
        type="range"
        min="10"
        max="60"
        step="5"
        bind:value={fps}
        class="w-full accent-green-500"
      />
    </div>

  </div>

  <button
    class="w-full py-3 bg-gradient-to-r from-green-500 to-blue-600 rounded-lg font-bold text-white shadow-lg
      hover:from-green-400 hover:to-blue-500 disabled:opacity-50 disabled:cursor-not-allowed transition-all"
    on:click={handleSubmit}
    {disabled}
  >
    {isLoading ? "Processing..." : "Start Transformation"}
  </button>
</div>
