from django import forms
from .models import Project
from apps.accounts.models import ElevenLabsVoice, ElevenLabsModel


class ProjectCreateForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ('title', 'description', 'elevenlabs_voice', 'elevenlabs_model')
        labels = {
            'title': '제목',
            'description': '설명',
            'elevenlabs_voice': 'TTS 보이스',
            'elevenlabs_model': 'TTS 모델',
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-input'
        self.fields['description'].required = False
        self.fields['description'].widget = forms.Textarea(attrs={
            'class': 'form-input',
            'rows': 3,
            'placeholder': '프로젝트 설명 (선택)',
        })
        self.fields['elevenlabs_voice'].queryset = ElevenLabsVoice.objects.all()
        self.fields['elevenlabs_voice'].required = True
        self.fields['elevenlabs_voice'].empty_label = '선택하세요'
        self.fields['elevenlabs_model'].queryset = ElevenLabsModel.objects.all()
        self.fields['elevenlabs_model'].required = True
        self.fields['elevenlabs_model'].empty_label = '선택하세요'
        default_model = ElevenLabsModel.objects.filter(is_default=True).first()
        if default_model and not self.instance.pk:
            self.fields['elevenlabs_model'].initial = default_model.pk

    def clean_title(self):
        title = self.cleaned_data['title']
        if self.user and Project.objects.filter(user=self.user, title=title).exists():
            raise forms.ValidationError('같은 이름의 프로젝트가 이미 존재합니다.')
        return title
