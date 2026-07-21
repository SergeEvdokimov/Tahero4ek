__all__ = ["BootstrapForm"]

import django.forms


class BootstrapForm(django.forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field_name, field in self.fields.items():
            widget = field.widget

            # Используем build_attrs для правильной обработки атрибутов
            extra_attrs = {}

            if isinstance(widget, django.forms.CheckboxInput):
                extra_attrs["class"] = "form-check-input"
            elif isinstance(
                widget,
                (django.forms.Select, django.forms.SelectMultiple),
            ):
                extra_attrs["class"] = "form-select"
            else:
                extra_attrs["class"] = "form-control"

            # Объединяем атрибуты
            widget.attrs = widget.build_attrs(extra_attrs)
