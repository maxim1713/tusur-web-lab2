"""
Лабораторная работа № 2, вариант 14. Веб-сервис «Киносеансы».

Сервис хранит список сеансов, сортирует его, считает статистику,
добавляет, изменяет (целиком или частично) и удаляет записи.
Документация открывается по адресу http://127.0.0.1:5000/
"""
import hashlib
import re
from datetime import datetime

from flask import Flask, request
from flask_restx import Api, Resource, fields, reqparse

# токен, по которому проверяется размещенный сервис
VERIFY_TOKEN = 'TUSUR-LEDIN-20261230-5024EE03'

app = Flask(__name__)
# русские буквы в ответах передаются без кодов вида \u0444,
# каждое поле записывается на отдельной строке
app.config['RESTX_JSON'] = {'ensure_ascii': False, 'indent': 2}
# в сообщении об ошибке 404 не нужны подсказки с похожими адресами
app.config['RESTX_ERROR_404_HELP'] = False
# на странице документации сразу виден список запросов
app.config['SWAGGER_UI_DOC_EXPANSION'] = 'list'
api = Api(app, version='1.0', title='Киносеансы',
          description='Веб-сервис с расписанием кинотеатров')
# все адреса сервиса начинаются с /api/seances
ns = api.namespace('seances', path='/api/seances',
                   description='Работа с сеансами')


def seance_fields(required):
    """Поля, которые присылает клиент: все обязательные или нет."""
    return {
        'film': fields.String(required=required, min_length=1,
                              example='Солярис',
                              description='Название фильма'),
        'cinema': fields.String(required=required, min_length=1,
                                example='Космос', description='Кинотеатр'),
        'start': fields.String(required=required, example='2026-12-26 18:30',
                               description='Начало сеанса'),
        'duration': fields.Integer(required=required, min=1, example=169,
                                   description='Продолжительность, мин'),
        'price': fields.Integer(required=required, min=0, example=350,
                                description='Цена билета, руб'),
        'seats': fields.Integer(required=required, min=0, example=40,
                                description='Свободные места')}


# Модель данных. По ней проверяются запросы и строится документация.
seance_model = ns.model('Seance', {
    'id': fields.Integer(readonly=True, description='Номер сеанса'),
    **seance_fields(required=True)})

# модель для PATCH: можно прислать только те поля, которые меняются
patch_model = ns.model('SeancePatch', seance_fields(required=False))

# статистика по одному числовому полю
stat_model = ns.model('Stat', {
    'min': fields.Integer(description='Минимум'),
    'max': fields.Integer(description='Максимум'),
    'average': fields.Float(description='Среднее')})

# статистика по всем числовым полям
stats_model = ns.model('Stats', {
    'duration': fields.Nested(stat_model),
    'price': fields.Nested(stat_model),
    'seats': fields.Nested(stat_model)})

# поля, которые присылает клиент (номер назначает сервис)
FIELDS = ['film', 'cinema', 'start', 'duration', 'price', 'seats']
NUMBERS = ['duration', 'price', 'seats']

# Записи хранятся в оперативной памяти, после перезапуска сервиса
# список снова станет таким.
seances = [
    {'id': 1, 'film': 'Бриллиантовая рука', 'cinema': 'Звезда',
     'start': '2026-12-26 12:00', 'duration': 100, 'price': 250, 'seats': 64},
    {'id': 2, 'film': 'Солярис', 'cinema': 'Космос',
     'start': '2026-12-26 18:30', 'duration': 169, 'price': 350, 'seats': 40},
    {'id': 3, 'film': 'Ирония судьбы', 'cinema': 'Октябрь',
     'start': '2026-12-31 15:00', 'duration': 184, 'price': 400, 'seats': 12},
    {'id': 4, 'film': 'Кавказская пленница', 'cinema': 'Звезда',
     'start': '2026-12-27 10:15', 'duration': 82, 'price': 200, 'seats': 75},
    {'id': 5, 'film': 'Солярис', 'cinema': 'Октябрь',
     'start': '2026-12-28 20:45', 'duration': 169, 'price': 450, 'seats': 0},
]

# параметры сортировки: /api/seances/?sort=price&order=desc
sort_args = reqparse.RequestParser()
sort_args.add_argument('sort', choices=['id'] + FIELDS, default='id',
                       location='args', help='Поле для сортировки')
sort_args.add_argument('order', choices=['asc', 'desc'], default='asc',
                       location='args', help='asc - по возрастанию, '
                                             'desc - по убыванию')


def find(id):
    """Найти сеанс по номеру или вернуть ошибку 404."""
    for seance in seances:
        if seance['id'] == id:
            return seance
    ns.abort(404, f'Сеанс {id} не найден')


def read_seance(partial=False):
    """Взять поля сеанса из тела запроса и проверить дату.

    Если partial=True, достаточно хотя бы одного поля.
    """
    payload = ns.payload
    # запрос уже проверен по модели, но без тела функция работать не может
    if not isinstance(payload, dict):
        ns.abort(400, 'В теле запроса нужен объект JSON')
    data = {name: payload[name] for name in FIELDS if name in payload}
    if partial and not data:
        ns.abort(400, 'Не указано ни одного поля сеанса')
    if not partial and len(data) < len(FIELDS):
        ns.abort(400, 'Указаны не все поля сеанса')
    if 'start' in data:
        try:
            start = datetime.strptime(data['start'], '%Y-%m-%d %H:%M')
        except ValueError:
            ns.abort(400, 'Начало сеанса нужно записать так: 2026-12-26 18:30')
        # Дата хранится в одном виде: год, месяц, день, время.
        # Такие строки сортируются в порядке времени.
        data['start'] = start.strftime('%Y-%m-%d %H:%M')
    return data


@ns.route('/')
class SeanceList(Resource):
    @ns.expect(sort_args)
    @ns.marshal_list_with(seance_model)
    def get(self):
        """Список сеансов с сортировкой по любому полю"""
        args = sort_args.parse_args()
        return sorted(seances, key=lambda seance: seance[args['sort']],
                      reverse=args['order'] == 'desc')

    @ns.expect(seance_model, validate=True)
    @ns.marshal_with(seance_model, code=201)
    @ns.response(400, 'Неверные данные')
    def post(self):
        """Добавить сеанс"""
        data = read_seance()
        # номер на единицу больше самого большого из имеющихся
        data['id'] = max([s['id'] for s in seances], default=0) + 1
        seances.append(data)
        return data, 201


@ns.route('/<int:id>')
@ns.param('id', 'Номер сеанса')
@ns.response(404, 'Сеанс не найден')
class SeanceItem(Resource):
    @ns.marshal_with(seance_model)
    def get(self, id):
        """Один сеанс"""
        return find(id)

    @ns.expect(seance_model, validate=True)
    @ns.marshal_with(seance_model)
    @ns.response(400, 'Неверные данные')
    def put(self, id):
        """Заменить все поля сеанса"""
        seance = find(id)
        seance.update(read_seance())
        return seance

    @ns.expect(patch_model, validate=True)
    @ns.marshal_with(seance_model)
    @ns.response(400, 'Неверные данные')
    def patch(self, id):
        """Изменить отдельные поля сеанса"""
        seance = find(id)
        # меняются только присланные поля, остальные остаются прежними
        seance.update(read_seance(partial=True))
        return seance

    @ns.response(204, 'Сеанс удален')
    def delete(self, id):
        """Удалить сеанс"""
        seances.remove(find(id))
        return '', 204


@ns.route('/stats')
@ns.response(404, 'Список сеансов пуст')
class SeanceStats(Resource):
    @ns.marshal_with(stats_model)
    def get(self):
        """Минимум, максимум и среднее по числовым полям"""
        if not seances:
            ns.abort(404, 'Список сеансов пуст')
        result = {}
        for name in NUMBERS:
            values = [seance[name] for seance in seances]
            result[name] = {'min': min(values), 'max': max(values),
                            'average': round(sum(values) / len(values), 2)}
        return result


def normalize_text(text):
    """Привести текст к одному виду, чтобы хеш не зависел от отступов."""
    # пробелы по краям строк и пустые строки убираются
    lines = [line.strip() for line in text.splitlines()]
    lines = [line for line in lines if line]
    # несколько пробелов подряд заменяются одним
    lines = [re.sub(r'\s+', ' ', line) for line in lines]
    return '\n'.join(lines)


@app.after_request
def add_verify_hash(response):
    """Добавить хеш к ответу на GET, если в нем есть запись с токеном."""
    if (request.method == 'GET' and request.path.startswith('/api/')
            and response.status_code == 200):
        body = response.get_data(as_text=True)
        if VERIFY_TOKEN in body:
            response.headers['X-Verify-Hash'] = hashlib.sha256(
                normalize_text(body).encode('utf-8')).hexdigest()
    return response


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000)
