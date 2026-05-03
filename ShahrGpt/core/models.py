from django.db import models
from django.contrib.auth.models import(
    AbstractBaseUser,
    BaseUserManager,
    PermissionsMixin
)

class UserManager(BaseUserManager):
    def create_user(self,phonenumber, password=None,**extra_fields):
        if not phonenumber:
            raise ValueError("Users must have a phone number")

        email = extra_fields.pop('email', None)

        if email:
            email = self.normalize_email(email).lower()

        user = self.model(
            phonenumber=phonenumber,
            email=email,
            **extra_fields
        )
        user.set_password(password)
        user.save(using= self._db)

        return user

    def create_superuser(self,phonenumber , password,**extra_fields):
        user = self.create_user(phonenumber, password, **extra_fields)
        user.is_staff = True
        user.is_superuser = True
        user.save(using=self._db)

        return user


class Job(models.Model):
    occupation = models.CharField(max_length=225)
    description = models.TextField()
    is_active = models.BooleanField(default=True)

class User(AbstractBaseUser, PermissionsMixin):
    phonenumber = models.CharField(max_length= 13, unique=True)
    email = models.EmailField(max_length=225, null=True, blank=True)
    job = models.ForeignKey(Job, on_delete=models.SET_NULL, null=True, blank=True, related_name="users")
    name = models.CharField(max_length=225, null=True, blank=True)
    surename = models.CharField(max_length=225, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    USERNAME_FIELD = 'phonenumber'

    objects = UserManager()