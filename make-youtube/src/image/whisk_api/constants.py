from enum import Enum


class ImageAspectRatio(str, Enum):
    SQUARE = "IMAGE_ASPECT_RATIO_SQUARE"
    PORTRAIT = "IMAGE_ASPECT_RATIO_PORTRAIT"
    LANDSCAPE = "IMAGE_ASPECT_RATIO_LANDSCAPE"


class VideoAspectRatio(str, Enum):
    SQUARE = "VIDEO_ASPECT_RATIO_SQUARE"
    PORTRAIT = "VIDEO_ASPECT_RATIO_PORTRAIT"
    LANDSCAPE = "VIDEO_ASPECT_RATIO_LANDSCAPE"


class ImageGenerationModel(str, Enum):
    IMAGEN_3_5 = "IMAGEN_3_5"


class ImageRefinementModel(str, Enum):
    GEM_PIX = "GEM_PIX"


class VideoGenerationModel(str, Enum):
    VEO_3_1 = "VEO_3_1_I2V_12STEP"
    VEO_FAST_3_1 = "veo_3_1_i2v_s_fast"


class MediaType(str, Enum):
    IMAGE = "IMAGE"
    VIDEO = "VIDEO"
