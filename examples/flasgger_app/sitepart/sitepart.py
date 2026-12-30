"""Отдельная часть сайта: палитры цветов."""
from flask import Blueprint, abort, jsonify

sitepart = Blueprint('sitepart', __name__)


@sitepart.route('/colors/<palette>/')
def colors(palette):
    """Цвета палитры
    ---
    parameters:
      - name: palette
        in: path
        type: string
        enum: ['all', 'rgb', 'cmyk']
        required: true
        default: all
    definitions:
      Palette:
        type: object
        properties:
          palette_name:
            type: array
            items:
              $ref: '#/definitions/Color'
      Color:
        type: string
    responses:
      200:
        description: Список цветов
        schema:
          $ref: '#/definitions/Palette'
        examples:
          rgb: ['red', 'green', 'blue']
    """
    all_colors = {'cmyk': ['cyan', 'magenta', 'yellow', 'black'],
                  'rgb': ['red', 'green', 'blue']}
    if palette == 'all':
        return jsonify(all_colors)
    if palette not in all_colors:
        abort(404)
    return jsonify({palette: all_colors[palette]})
