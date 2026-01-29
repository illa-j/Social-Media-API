import os
import uuid

from django.contrib.auth import get_user_model
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.core.validators import RegexValidator, MinLengthValidator
from django.db import models
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.utils.text import slugify
from django.utils.translation import gettext_lazy as _
from django_countries.fields import CountryField


def profile_image_file_path(instance, filename):
    _, extension = os.path.splitext(filename)
    filename = f"{slugify(instance.full_name)}-{uuid.uuid4()}{extension}"

    return os.path.join("uploads/profile_pictures/", filename)


def post_image_file_path(instance, filename):
    _, extension = os.path.splitext(filename)
    filename = f"{slugify(instance.author.full_name)}-{uuid.uuid4()}{extension}"

    return os.path.join("uploads/post_pictures/", filename)


class Profile(models.Model):
    class Gender(models.TextChoices):
        M = "M", "Male"
        F = "F", "Female"
        O = "O", "Other"
        N = "N", "Prefer not to say"

    user = models.OneToOneField(
        get_user_model(),
        on_delete=models.CASCADE,
        related_name="profile",
    )
    username = models.CharField(
        max_length=100,
        unique=True,
        help_text=_(
            "Required. 150 characters or fewer. Letters, digits and @/./+/-/_ only."
        ),
        validators=[
            UnicodeUsernameValidator()
        ],
        error_messages={
            "unique": _("A user with that username already exists."),
        },
    )
    first_name = models.CharField(_("first name"), max_length=150, blank=True)
    last_name = models.CharField(_("last name"), max_length=150, blank=True)
    picture = models.ImageField(
        upload_to=profile_image_file_path,
        blank=True
    )
    bio = models.CharField(
        max_length=500,
        blank=True
    )
    birth_date = models.DateField(
        blank=True,
        null=True
    )
    gender = models.CharField(
        max_length=1,
        choices=Gender.choices,
        default=Gender.N
    )
    country = CountryField(
        help_text="Select your country",
    )
    phone_number = models.CharField(
        help_text="Phone number must be entered in the format: '+999999999'. Up to 15 digits allowed.",
        max_length=20,
        validators=[
            RegexValidator(
                regex=r'^\+?1?\d{9,15}$',
                message="Phone number must be entered in the format: '+999999999'. Up to 15 digits allowed."
            )
        ]
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    following = models.ManyToManyField(
        "self",
        symmetrical=False,
        related_name="followers",
        blank=True,
    )

    @property
    def followers(self):
        return Profile.objects.filter(following=self)

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"


class Post(models.Model):
    author = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name="posts"
    )
    title = models.CharField(
        max_length=100
    )
    content = models.CharField(
        max_length=1000,
        validators=[
            MinLengthValidator(50)
        ]
    )
    image = models.ImageField(upload_to=post_image_file_path, blank=True)
    published_at = models.DateTimeField(null=True, blank=True)
    is_published = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    likes = models.ManyToManyField(
        Profile,
        related_name="posts_liked",
        blank=True
    )

    @property
    def likes_count(self):
        return self.likes.count()

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def clean(self):
        if self.published_at and self.published_at < timezone.now():
            if not self.is_published:
                raise ValidationError("Scheduled time must be in the future")

    class Meta:
        ordering = ("created_at",)
        unique_together = ("author", "title")


class Comment(models.Model):
    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        related_name="comments"
    )
    author = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name="comments"
    )
    content = models.CharField(
        max_length=255,
        validators=[
            MinLengthValidator(10)
        ]
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("created_at",)
