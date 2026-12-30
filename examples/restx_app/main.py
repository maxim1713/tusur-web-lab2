"""Пример 2. Документация с помощью библиотеки Flask-RESTX.

Документация открывается по адресу http://127.0.0.1:5000/
"""
from random import uniform

from flask import Flask
from flask_restx import Api, Resource, fields, reqparse

from part.part import api as part_api
from part.parttmpl import templ

app = Flask(__name__)
# на странице документации сразу виден список запросов
app.config['SWAGGER_UI_DOC_EXPANSION'] = 'list'
api = Api(app, title='Примеры API')

# первая часть API: http://127.0.0.1:5000/main/
main_ns = api.namespace('main', description='Основная часть')


@main_ns.route('/')
class MainClass(Resource):
    def get(self):
        """Получить данные"""
        return {'status': 'Got new data'}

    def post(self):
        """Отправить данные"""
        return {'status': 'Posted new data'}


# вторая часть описана в другом файле: http://127.0.0.1:5000/part/
api.add_namespace(part_api)
# обычная страница, которая не входит в API: http://127.0.0.1:5000/templ/
app.register_blueprint(templ, url_prefix='/templ')

# третья часть работает с массивом: http://127.0.0.1:5000/list/
list_ns = api.namespace('list', description='Работа с массивом')

array_model = list_ns.model('list', {
    'len': fields.Integer(description='Размер массива'),
    'array': fields.List(fields.Float, required=True,
                         description='Элементы массива')})
minmax_model = list_ns.model('minmax', {'min': fields.Float,
                                        'max': fields.Float})

# массив хранится в оперативной памяти
all_array = [1.0]


@list_ns.route('/')
class ListClass(Resource):
    @list_ns.marshal_with(array_model)
    def get(self):
        """Получить массив"""
        return {'len': len(all_array), 'array': all_array}

    @list_ns.expect(array_model, validate=True)
    @list_ns.marshal_with(array_model)
    def post(self):
        """Заменить массив новым"""
        global all_array
        all_array = list_ns.payload['array']
        return {'len': len(all_array), 'array': all_array}


@list_ns.route('/minmax')
class MinMaxClass(Resource):
    @list_ns.marshal_with(minmax_model)
    def get(self):
        """Минимум и максимум массива"""
        if not all_array:
            list_ns.abort(404, 'Массив пуст')
        return {'min': min(all_array), 'max': max(all_array)}


# параметры запроса: /list/makerand?len=7&minval=1&maxval=12
rand_args = reqparse.RequestParser()
rand_args.add_argument('len', type=int, default=5, location='args')
rand_args.add_argument('minval', type=float, default=0, location='args')
rand_args.add_argument('maxval', type=float, default=1, location='args')


@list_ns.route('/makerand')
class MakeArrayClass(Resource):
    @list_ns.expect(rand_args)
    @list_ns.marshal_with(array_model)
    def get(self):
        """Массив случайных чисел от minval до maxval"""
        args = rand_args.parse_args()
        array = [round(uniform(args['minval'], args['maxval']), 3)
                 for i in range(args['len'])]
        return {'len': len(array), 'array': array}


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000)
