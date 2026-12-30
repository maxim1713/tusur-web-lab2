"""Пример 1. Документация Swagger с помощью библиотеки Flasgger.

Документация открывается по адресу http://127.0.0.1:5000/apidocs/
"""
from flask import Blueprint, Flask, abort, jsonify
from flasgger import Swagger

from sitepart.sitepart import sitepart

app = Flask(__name__)
# документация строится по описаниям в строках документации функций
swagger = Swagger(app)
# основная часть сайта
main = Blueprint('main', __name__)


@main.route('/info/<about>/')
def info(about):
    """Сведения о сервисе
    ---
    parameters:
      - name: about
        in: path
        type: string
        enum: ['all', 'version', 'author', 'year']
        required: true
        default: all
    definitions:
      About:
        type: string
    responses:
      200:
        description: Строка со сведениями
        schema:
          $ref: '#/definitions/About'
        examples:
          version: '1.0'
    """
    all_info = {'all': 'main_author 1.0 2026', 'version': '1.0',
                'author': 'main_author', 'year': '2026'}
    if about not in all_info:
        abort(404)
    return jsonify({about: all_info[about]})


# у каждой части сайта свой начальный адрес
app.register_blueprint(main, url_prefix='/')
app.register_blueprint(sitepart, url_prefix='/sitepart')

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000)
