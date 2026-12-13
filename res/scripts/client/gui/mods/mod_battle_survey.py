# -*- coding: utf-8 -*-
import logging

import BigWorld

_MOD_ID = 'battle_survey'
_logger = logging.getLogger(__name__)
_cleanup = None


def init():
    global _cleanup
    if _cleanup is not None:
        return

    try:
        from gui.modsSettingsApi import g_modsSettingsApi, templates
        from gui.shared.utils import getPlayerDatabaseID
        from survey.gui.game_control import SurveyChannelHandler
        from SurveyConstants import SURVEY_ANSWERS
    except ImportError:
        _logger.exception('Battle survey mod could not load its dependencies')
        return

    labels, answers = zip(
        ('Закрыть опрос', SURVEY_ANSWERS.CANCELED),
        ('Очень не понравился', SURVEY_ANSWERS.WORST),
        ('Не понравился', SURVEY_ANSWERS.BAD),
        ('Нейтрально', SURVEY_ANSWERS.NEUTRAL),
        ('Понравился', SURVEY_ANSWERS.GOOD),
        ('Очень понравился', SURVEY_ANSWERS.BEST),
    )
    selection = {'enabled': True, 'answer': answers[0]}

    def on_settings_changed(linkage, settings):
        if linkage != _MOD_ID or settings is None:
            return

        index = settings.get('answer', 0)
        if not isinstance(index, (int, long)) or not 0 <= index < len(answers):
            index = 0
        selection.update(enabled=settings.get('enabled', True), answer=answers[index])

    api = g_modsSettingsApi
    template = {
        'modDisplayName': 'Оценка боя',
        'enabled': True,
        'column1': [templates.createDropdown('Ответ на опрос', 'answer', labels, 0)],
        'column2': [],
    }
    previous = api.state['settings'].get(_MOD_ID, {})
    settings = api.setModTemplate(_MOD_ID, template, on_settings_changed)
    if settings is None:
        api.onSettingsChanged -= on_settings_changed
        _logger.error('Battle survey settings registration failed')
        return

    if 'withoutArtillery' in previous:
        settings['answer'] = previous['withoutArtillery']
        settings['enabled'] = previous.get('enabled', True)
        api.saveState()
    on_settings_changed(_MOD_ID, settings)

    open_window = SurveyChannelHandler.findAndLoadWindow
    survey_window = SurveyChannelHandler.SurveyViewWindow

    def open_survey(unique, window_class, arena_id, timeout):
        if selection['enabled'] and window_class is survey_window:
            try:
                database_id = getPlayerDatabaseID()
                if database_id:
                    player = BigWorld.player()
                    player.AccountSurveyComponent.sendSurveyResult(database_id, arena_id, selection['answer'])
                    return
            except Exception:
                _logger.exception('Battle survey automatic answer failed')
        return open_window(unique, window_class, arena_id, timeout)

    def cleanup():
        if SurveyChannelHandler.findAndLoadWindow is open_survey:
            SurveyChannelHandler.findAndLoadWindow = open_window
        api.onSettingsChanged -= on_settings_changed

    SurveyChannelHandler.findAndLoadWindow = open_survey
    _cleanup = cleanup


def fini():
    global _cleanup
    if _cleanup is not None:
        _cleanup()
        _cleanup = None
