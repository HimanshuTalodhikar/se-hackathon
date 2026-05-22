from transformers import BlipProcessor, BlipForConditionalGeneration
from PIL import Image


class SceneCaptionAI:
    def __init__(self):
        print("Loading AI scene captioning model...", flush=True)

        self.processor = BlipProcessor.from_pretrained(
            "Salesforce/blip-image-captioning-base"
        )

        self.model = BlipForConditionalGeneration.from_pretrained(
            "Salesforce/blip-image-captioning-base"
        )

        print("AI scene captioning model loaded", flush=True)

    def generate_caption(self, frame_rgb):
        image = Image.fromarray(frame_rgb)

        inputs = self.processor(image, return_tensors="pt")

        output = self.model.generate(
            **inputs,
            max_new_tokens=30
        )

        caption = self.processor.decode(
            output[0],
            skip_special_tokens=True
        )

        return caption