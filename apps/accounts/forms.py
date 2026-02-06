from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User, SiteConfig, ElevenLabsVoice, ElevenLabsModel


class SignupForm(UserCreationForm):
    class Meta:
        model = User
        fields = ('username', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-input'


class UserSettingsForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ('activity_display',)
        labels = {
            'activity_display': '활동 표시 수준',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-input'


class ElevenLabsForm(forms.ModelForm):
    class Meta:
        model = SiteConfig
        fields = ('elevenlabs_api_key',)
        labels = {
            'elevenlabs_api_key': 'API 키',
        }
        widgets = {
            'elevenlabs_api_key': forms.PasswordInput(render_value=True),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-input'
            field.required = False


class WhiskCookiesForm(forms.ModelForm):
    class Meta:
        model = SiteConfig
        fields = ('whisk_cookies',)
        labels = {
            'whisk_cookies': 'Whisk 쿠키 (JSON)',
        }
        widgets = {
            'whisk_cookies': forms.Textarea(attrs={'rows': 6, 'style': 'font-family:monospace; font-size:0.85rem;'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-input'
            field.required = False


class ElevenLabsVoiceForm(forms.ModelForm):
    class Meta:
        model = ElevenLabsVoice
        fields = ('voice_id', 'name')
        labels = {
            'voice_id': 'Voice ID',
            'name': '보이스 이름',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-input'


class ElevenLabsModelForm(forms.ModelForm):
    class Meta:
        model = ElevenLabsModel
        fields = ('model_id', 'name', 'is_default')
        labels = {
            'model_id': 'Model ID',
            'name': '모델 이름',
            'is_default': '기본 모델',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if isinstance(field.widget, forms.CheckboxInput):
                continue
            field.widget.attrs['class'] = 'form-input'
