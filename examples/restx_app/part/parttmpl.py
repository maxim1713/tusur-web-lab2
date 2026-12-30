"""Обычная страница сайта, подключенная через Blueprint."""
from flask import Blueprint

templ = Blueprint('templ', __name__)


@templ.route('/')
def index():
    return 'template'
