import random
from argparse import ArgumentParser
from typing import Any

from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError, transaction

from catalog.factories import CategoryFactory, ProductFactory
from catalog.models import Category, Product
from catalog.providers import _INSTRUMENTS_BY_CATEGORY
from demo_project.factories import UserFactory

MAX_USER_ATTEMPTS = 1000


class Command(BaseCommand):
    """Populate the demo store with random categories and products."""

    help = "Generate demo categories and distribute products randomly over them."

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument(
            "--count", type=int, default=20, help="Total products (default: 20)."
        )
        parser.add_argument(
            "--categories", type=int, default=4, help="Categories (default: 4)."
        )

        parser.add_argument(
            "--create-users",
            type=int,
            default=0,
            help="Users to create; their credentials are printed (default: 0).",
        )

    def handle(
        self,
        *args: Any,
        count: int,
        categories: int,
        create_users: int,
        **options: Any,
    ) -> None:
        if categories < 1:
            raise CommandError("--categories must be at least 1.")
        if categories > len(_INSTRUMENTS_BY_CATEGORY):
            raise CommandError(
                f"--categories can be at most {len(_INSTRUMENTS_BY_CATEGORY)}."
            )
        if create_users < 0:
            raise CommandError("--create-users cannot be negative.")
        if count < categories:
            raise CommandError("--count must be at least --categories.")

        # Keep generated SKUs unique across repeated runs.
        last_pk = Product.objects.order_by("-pk").values_list("pk", flat=True).first()
        ProductFactory.reset_sequence(last_pk or 0)

        # CategoryFactory get-or-creates on slug, so repeats must be discarded.
        category_objs: dict[int, Category] = {}
        while len(category_objs) < categories:
            category = CategoryFactory()
            category_objs[category.pk] = category

        for category, amount in zip(
            category_objs.values(), self._distribute(count, categories), strict=True
        ):
            for _ in range(amount):
                ProductFactory(category=category)
            self.stdout.write(f"{category.name}: {amount} products")

        self.stdout.write(
            self.style.SUCCESS(f"Created {count} products in {categories} categories.")
        )

        if create_users:
            self.stdout.write("Created users (username / password):")
            created = 0
            for _ in range(MAX_USER_ATTEMPTS):
                if created == create_users:
                    break
                try:
                    with transaction.atomic():
                        user = UserFactory()
                except IntegrityError:
                    continue
                created += 1
                self.stdout.write(f"{user.username} / {user.raw_password}")
            if created < create_users:
                raise CommandError(
                    f"Only {created} of {create_users} users created after "
                    f"{MAX_USER_ATTEMPTS} attempts."
                )

    @staticmethod
    def _distribute(count: int, buckets: int) -> list[int]:
        """Randomly split ``count`` into ``buckets`` parts of at least one."""
        cuts = sorted(random.sample(range(1, count), buckets - 1))
        bounds = [0, *cuts, count]
        return [b - a for a, b in zip(bounds, bounds[1:])]
