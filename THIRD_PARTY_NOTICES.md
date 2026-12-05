# Third-party components

Dictate itself is released under the MIT license. The built app also includes the following third-party components,
They are each subject to their own license; the full license text is placed with the component in the App package
`Contents/Resources/site-packages/*.dist-info/` directory.

| Component | Purpose | License | Project Address |
| --- | --- | --- | --- |
| Qwen3-ASR model weights | Speech recognition model | Apache-2.0 | <https://huggingface.co/Qwen/Qwen3-ASR-0.6B> |
| mlx-qwen3-asr | MLX inference implementation | Apache-2.0 | <https://github.com/moona3k/mlx-qwen3-asr> |
| MLX/mlx-metal | Apple Silicon Machine Learning Framework | MIT | <https://github.com/ml-explore/mlx> |
| PyObjC | macOS native API binding | MIT | <https://github.com/ronaldoussoren/pyobjc> |
| rumps | Menu bar App package | BSD-3-Clause | <https://github.com/jaredks/rumps> |
| sounddevice | Audio input | MIT | <https://github.com/spatialaudio/python-sounddevice> |
| NumPy | Audio array processing | BSD-3-Clause | <https://numpy.org> |
| huggingface_hub | Model download | Apache-2.0 | <https://github.com/huggingface/huggingface_hub> |
| tqdm | Download progress bar | MPL-2.0 AND MIT | <https://github.com/tqdm/tqdm> |
| CPython (python-build-standalone) | Built-in Python runtime | PSF-2.0 | <https://github.com/astral-sh/python-build-standalone> |

Model weights are downloaded on demand by the user when first launched and are not distributed with the App.
