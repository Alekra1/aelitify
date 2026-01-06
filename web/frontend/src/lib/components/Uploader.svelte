<script>
  import { createEventDispatcher } from "svelte";

  export let previewUrl = null;

  const dispatch = createEventDispatcher();
  let isDragging = false;
  let input;

  function handleDrop(e) {
    e.preventDefault();
    isDragging = false;

    const file = e.dataTransfer.files[0];
    if (file && file.type.startsWith("image/")) {
      dispatch("select", file);
    }
  }

  function handleChange(e) {
    const file = e.target.files[0];
    if (file) {
      dispatch("select", file);
    }
  }
</script>

<button
  type="button"
  class="w-full border-2 border-dashed rounded-xl p-8 text-center transition-colors cursor-pointer relative group
    {isDragging
    ? 'border-green-500 bg-green-500/10'
    : 'border-gray-600 hover:border-gray-500 hover:bg-gray-800'}"
  on:dragover|preventDefault={() => (isDragging = true)}
  on:dragleave={() => (isDragging = false)}
  on:drop={handleDrop}
  on:click={() => input.click()}
>
  <input
    type="file"
    accept="image/*"
    class="hidden"
    bind:this={input}
    on:change={handleChange}
  />

  <div class="flex flex-col items-center gap-2">
    <div class="text-4xl mb-2">📁</div>
    {#if previewUrl}
      <p class="font-medium text-green-400">Image selected</p>
      <p class="text-xs text-gray-500">Click or drag to replace</p>
    {:else}
      <p class="font-medium text-gray-300">Drop image here</p>
      <p class="text-xs text-gray-500">or click to browse</p>
    {/if}
  </div>
</button>
