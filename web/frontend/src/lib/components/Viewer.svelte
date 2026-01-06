<script>
  export let frames = [];
  export let currentFrameIndex = 0;

  $: frame = frames[currentFrameIndex];
</script>

<div class="w-full h-full flex items-center justify-center">
  <!-- Pixel Mode -->
  <img
    src={frame}
    alt="Animation Frame"
    class="max-w-full max-h-full object-contain"
  />
</div>
