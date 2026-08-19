__all__ = ["ExperienceManager"]

import django.db.models

import experience.models


class ExperienceManager(django.db.models.Manager):
    def on_main(self, experience_type):
        if experience_type:
            queryset = self.get_queryset().filter(
                is_active=True,
                experience_type=experience_type,
            )
        else:
            queryset = self.get_queryset().filter(is_active=True)

        # order first (admin "порядок"), then -start_date, then pk so OFFSET
        # pagination stays stable when many rows share the same order value.
        return (
            queryset.annotate(
                document_count=django.db.models.Count(
                    "documents",
                    distinct=True,
                ),
            )
            .prefetch_related(
                django.db.models.Prefetch("skills"),
            )
            .order_by(
                experience.models.Experience.order.field.name,
                f"-{experience.models.Experience.start_date.field.name}",
                "pk",
            )
        )

    def detail(self, pk):
        return (
            self.get_queryset()
            .filter(is_active=True, pk=pk)
            .prefetch_related(
                django.db.models.Prefetch("skills"),
                django.db.models.Prefetch("documents"),
            )
        )
