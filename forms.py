from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, TextAreaField, DecimalField, SelectField, DateField, IntegerField
from wtforms.validators import DataRequired, Length, Email, EqualTo, NumberRange

class LoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')

class RegisterForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(1,64)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired(), EqualTo('password2', message='Passwords must match')])
    password2 = PasswordField('Confirm password', validators=[DataRequired()])
    submit = SubmitField('Register')

class TransactionForm(FlaskForm):
    date = DateField('Tanggal', validators=[DataRequired()])
    description = StringField('Keterangan', validators=[DataRequired(), Length(max=256)])
    amount = IntegerField('Jumlah (dalam rupiah, tanpa pemisah)', validators=[DataRequired(), NumberRange(min=0)])
    type = SelectField('Tipe', choices=[('income','Pemasukan'),('expense','Pengeluaran')], validators=[DataRequired()])
    category = SelectField('Kategori', coerce=int, validators=[DataRequired()])
    account = SelectField('Akun', coerce=int, validators=[DataRequired()])
    note = TextAreaField('Catatan')
    submit = SubmitField('Simpan')

class CategoryForm(FlaskForm):
    name = StringField('Nama Kategori', validators=[DataRequired()])
    type = SelectField('Tipe', choices=[('income','Pemasukan'),('expense','Pengeluaran')], validators=[DataRequired()])
    submit = SubmitField('Simpan')

class AccountForm(FlaskForm):
    name = StringField('Nama Akun', validators=[DataRequired()])
    submit = SubmitField('Simpan')
