"""Часть API в отдельном файле: поиск записи по номеру."""
from flask_restx import Namespace, Resource, fields

api = Namespace('part', description='Записи')

info = api.model('part', {
    'id': fields.String(required=True, description='Номер'),
    'name': fields.String(required=True, description='Имя')})

INFO = [{'id': '1111', 'name': 'Alex'}]


@api.route('/')
class InfoList(Resource):
    @api.marshal_list_with(info)
    def get(self):
        """Все записи"""
        return INFO


@api.route('/<id>')
@api.param('id', 'Номер записи')
@api.response(404, 'Запись не найдена')
class InfoId(Resource):
    @api.marshal_with(info)
    def get(self, id):
        """Одна запись"""
        for item in INFO:
            if item['id'] == id:
                return item
        api.abort(404, 'Запись не найдена')
