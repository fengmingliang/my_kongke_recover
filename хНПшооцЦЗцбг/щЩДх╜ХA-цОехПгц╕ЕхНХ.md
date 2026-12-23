# 附录 A：控客云 API 端点清单（219 个）

来源：控客智能 Android v2.9.5 的 Retrofit 接口定义（`AccountInterface`、`HomeInterface`），静态解析。
`{xxx}` 为路径参数；Query 列出的是查询参数名。账号类接口（AccountInterface）在根路径 `/`，其余在 `/api/` 下。


## AccountInterfac

| 方法 | 路径 | 用途（方法名） | 参数 |
|---|---|---|---|
| DELETE | `user` | unregisterAccount | HeaderMap |
| GET | `admin/music/file` | getMooreLocalMusicList |  |
| GET | `image/verifyCode` | getImgVerifyCode | HeaderMap, QueryMap |
| GET | `region` | getRegion | HeaderMap |
| GET | `user` | getUserAccountInfo | HeaderMap |
| POST | `check/username` | checkUserAccount | HeaderMap, Body |
| POST | `check/verifyCode` | checkVerifyCode | HeaderMap, Body |
| POST | `forget/password` | forgotPwd | HeaderMap, Body |
| POST | `login` | login | HeaderMap, Body |
| POST | `logout` | logOut | HeaderMap |
| POST | `register` | register | HeaderMap, Body |
| POST | `send/verifyCode` | getVerifyCode | HeaderMap, Body |
| POST | `upload` | upLoadImg | HeaderMap |
| POST | `user` | updateUserAccountInfo | HeaderMap, Body |
| POST | `user/bind` | bindAccount | HeaderMap, Body |

## HomeInterfac

| 方法 | 路径 | 用途（方法名） | 参数 |
|---|---|---|---|
| DELETE | `battery/low/0` | clearLowBattery | HeaderMap |
| DELETE | `device/host/unbind/{userDeviceId}` | unbindHost | HeaderMap, Path |
| DELETE | `home/area/{areaId}` | deleteHomeArea | HeaderMap, Path |
| DELETE | `home/protection/{homeProtectId}` | removeProtection | HeaderMap, Path |
| DELETE | `home/room/{roomId}` | deleteHomeRoom | HeaderMap, Path |
| DELETE | `home/user/{HUID}` | deleteHomeUserInvite | HeaderMap, Path |
| DELETE | `home/{homeId}` | deleteHome | HeaderMap, Path |
| DELETE | `scene/{sceneId}` | deleteSceneOrMulti | HeaderMap, Path |
| DELETE | `thirdOAuth/token/{id}` | deleteThirdAuthInfo | HeaderMap, Path |
| DELETE | `user/device/cardPanel/{panelId}` | deleteCardPanelScene | HeaderMap, Path |
| DELETE | `user/device/mixLightTouchPanel/{panelId}` | deleteCustomPanelBindingData | value = "type" |
| DELETE | `user/device/mixPanel/{panelId}` | deleteLightDimmerBindingData | HeaderMap, Path, QueryMap |
| DELETE | `user/device/mode/{id}` | deleteUserLightMode | HeaderMap, Path |
| DELETE | `user/device/remoter/key/{id}` | deleteButton | HeaderMap, Path |
| DELETE | `user/device/scenePanel/{panelId}` | deleteScenePanelScene | HeaderMap, Path |
| DELETE | `user/device/{userDeviceId}` | deleteUserDevice | value = "isDestroy" |
| DELETE | `user/frequent/{frequentId}` | deleteFrequent | HeaderMap, Path |
| GET | `app/version` | getAppVersion | value = "appType" value = "versionName" value = "apkType" |
| GET | `common/device/relate/{userDeviceId}` | getDeviceRelatedData | HeaderMap, Path |
| GET | `device/category` | getDeviceCategoryList | value = "classId" |
| GET | `device/class` | getDeviceClassList | value = "classId" |
| GET | `device/gateway` | getHostGatewayList | HeaderMap |
| GET | `device/log` | getDeviceLog | value = "page" value = "pageSize" value = "userDeviceId" value = "logLevel" value = "propName" value = "logType" value = "startTime" value = "endTime" value = "isRead" |
| GET | `device/log` | getDeviceLogV2 | value = "page" value = "pageSize" value = "userDeviceId" value = "logLevel" value = "propName" value = "logType" value = "startTime" value = "endTime" value = "isRead" value = "noPropNames" |
| GET | `device/log/statistics` | getDeviceStatistics | value = "zoneId" value = "statisticsType" value = "userDeviceId" value = "propName" value = "startTime" value = "endTime" |
| GET | `device/type` | getDeviceTypeList | value = "cateId" |
| GET | `home` | getHome | value = "homeId" |
| GET | `home/area` | getHomeArea | value = "homeId" value = "countDevice" |
| GET | `home/protection/defend` | getHomeDefend | HeaderMap |
| GET | `home/room` | getHomeRoom | value = "roomId" value = "areaId" |
| GET | `home/user` | getHomeUserList | value = "homeId" |
| GET | `hostList` | getHostList | HeaderMap, QueryMap |
| GET | `moore/bind` | queryAuthDevice | value = "endpoint" |
| GET | `page/device` | getDeviceList | HeaderMap |
| GET | `page/deviceTypeHelpful` | getDeviceTypeHelpfulPage | value = "typeId" |
| GET | `page/indexRoom` | getCurrentHome | value = "areaId" |
| GET | `page/protection` | getHomeProtection | HeaderMap |
| GET | `page/scene` | getSceneAndMultiList | value = "areaId" |
| GET | `page/scene/device` | getDeviceSelectList | value = "sceneType" value = "filter" |
| GET | `protection` | getProtectionList | value = "isSmartK" |
| GET | `rc/brand` | getSmartRcBrands | value = "rcType" |
| GET | `rc/remoter` | getSmartRcBrandTypes | value = "brandId" |
| GET | `rc/remoter/keys` | getSmartRcCodes | value = "codeId" |
| GET | `scene` | getSceneAndMultiListV2 | value = "areaId" |
| GET | `scene` | getSceneOrMultiDescList | value = "sceneId" value = "keywords" value = "state" value = "manual" value = "sceneTypes" value = "areaId" value = "roomId" value = "filterNest" |
| GET | `scene/log` | getSceneLog | value = "startTime" value = "endTime" |
| GET | `scene/trigger` | getMultiTriggerList | value = "sceneId" value = "triggerType" value = "propName" value = "userDeviceId" |
| GET | `scene/{sceneId}` | getSceneOrMultiDetail | value = "timeZone" |
| GET | `test` | test |  |
| GET | `thirdOAuth/token` | getThirdAuthList | HeaderMap |
| GET | `tpl/getErrorName` | getVoiceUnknownNameList | HeaderMap |
| GET | `user/device` | searchUserDevice | HeaderMap, QueryMap |
| GET | `user/device/cache` | getDevicesCacheList | HeaderMap, QueryMap |
| GET | `user/device/cardPanel/{userDeviceId}` | getCardPanelInfo | HeaderMap, Path |
| GET | `user/device/check` | checkDevice | value = "deviceMac" value = "checkType" |
| GET | `user/device/doorLock/{userDeviceId}` | getDoorLockIdList | HeaderMap, Path |
| GET | `user/device/dynamic/mode/{userDeviceId}` | getColorTrendsModeList | HeaderMap, Path |
| GET | `user/device/mixLightTouchPanel/{userDeviceId}` | getCustomPanelBindDataList | HeaderMap, Path |
| GET | `user/device/mixPanel/{userDeviceId}` | getLightDimmerBindData | HeaderMap, Path |
| GET | `user/device/mode/{userDeviceId}` | getUserLightMode | HeaderMap, Path |
| GET | `user/device/remoter/key/{userDeviceId}` | getRcKeyList | HeaderMap, Path |
| GET | `user/device/scenePanel/{userDeviceId}` | getScenePanelInfo | HeaderMap, Path |
| GET | `user/device/voicePanel/{userDeviceId}` | getVoicePanelBindDeviceList | HeaderMap, Path |
| GET | `user/frequent` | getFrequentList | HeaderMap |
| GET | `v2/page/index` | getCurrentHomeV2 | value = "synUserHostList" |
| GET | `v2/page/protection` | getHomeProtectionIndex | HeaderMap |
| GET | `v2/page/protection/state` | getHomeProtectionState | HeaderMap |
| GET | `v2/scene` | getSceneOrMultiControlSimpleList | HeaderMap, QueryMap |
| GET | `v2/scene/{userDeviceId}` | getSceneOrMultiControlByDeviceId | HeaderMap, Path |
| GET | `v2/user/device` | searchSimpleDevice | HeaderMap, QueryMap |
| GET | `v2/user/device/group/updateIsVisible` | setGroupDeviceIsVisible | value = "userDeviceId" value = "isVisible" |
| GET | `v2/user/device/{userDeviceId}` | getSimpleDeviceById | HeaderMap, Path |
| GET | `ys/lock/temp/keys` | getEzOpenLockKeys | HeaderMap, QueryMap |
| POST | `device/action/control` | controlDevice | HeaderMap, Body |
| POST | `device/action/control` | setPlugEnableLocalControl | HeaderMap, Body |
| POST | `device/action/query` | checkPlugEnableLocalControl | HeaderMap, Body |
| POST | `device/action/query` | getCoordinatorVersion | HeaderMap, Body |
| POST | `device/action/query` | getCurtainOpenCloseStatus | HeaderMap, Body |
| POST | `device/action/query` | queryAndSetDevice | HeaderMap, Body |
| POST | `device/action/query` | queryDevice | HeaderMap, Body |
| POST | `device/action/query` | queryHumanBodySensorState | HeaderMap, Body |
| POST | `device/host/bind` | bindHost | HeaderMap, Body |
| POST | `device/log/count` | getDeviceLogNum | HeaderMap, Body |
| POST | `device/log/statistics` | getDeviceStatisticsPro | value = "zoneId" value = "statisticsType" value = "userDeviceId" value = "startTime" value = "endTime" |
| POST | `hisense/discover` | findHisenseDevice | HeaderMap, Body |
| POST | `hisense/token` | getHisenseAuthToken | HeaderMap, Body |
| POST | `home` | createHome | HeaderMap, Body |
| POST | `home/area` | createHomeArea | HeaderMap, Body |
| POST | `home/area/sort` | sortHomeArea | HeaderMap, Body |
| POST | `home/code` | getHomeCode | HeaderMap, Body |
| POST | `home/code/check` | checkHomeCode | HeaderMap, Body |
| POST | `home/makeOver` | applyMakeOverHome | HeaderMap, Body |
| POST | `home/protection` | addProtection | HeaderMap, Body |
| POST | `home/protection/batch` | addMultiProtection | HeaderMap, Body |
| POST | `home/protection/defend` | setDefendType | HeaderMap, Body |
| POST | `home/protection/sort` | sortProtection | HeaderMap, Body |
| POST | `home/room` | createHomeRoom | HeaderMap, Body |
| POST | `home/room/sort` | sortHomeRoom | HeaderMap, Body |
| POST | `home/sort` | sortHome | HeaderMap, Body |
| POST | `home/user` | inviteHomeUser | HeaderMap, Body |
| POST | `home/user/qrCode` | inviteHomeUserByCode | HeaderMap, Body |
| POST | `moore/bind` | authDevice | HeaderMap, Body |
| POST | `nj/dispatch` | authDevice | HeaderMap, Body |
| POST | `nj/dispatch` | checkHost | HeaderMap, Body |
| POST | `nj/dispatch` | comReqNj | HeaderMap, Body |
| POST | `nj/dispatch` | controlRcKey | HeaderMap, Body |
| POST | `nj/dispatch` | downloadLibCode | HeaderMap, Body |
| POST | `nj/dispatch` | getAirSwitchNodeHistory | HeaderMap, Body |
| POST | `nj/dispatch` | getAuthorizedDeviceList | HeaderMap, Body |
| POST | `nj/dispatch` | getAuthorizedMoorDeviceList | HeaderMap, Body |
| POST | `nj/dispatch` | getBackupList | HeaderMap, Body |
| POST | `nj/dispatch` | getCodeLibButtons | HeaderMap, Body |
| POST | `nj/dispatch` | getDefendDeviceList | HeaderMap, Body |
| POST | `nj/dispatch` | getDeviceFirmwareVersion | HeaderMap, Body |
| POST | `nj/dispatch` | getMusicList | HeaderMap, Body |
| POST | `nj/dispatch` | getPaneTheme | HeaderMap, Body |
| POST | `nj/dispatch` | getPanelDevCFG | HeaderMap, Body |
| POST | `nj/dispatch` | getPanelPageCFG | HeaderMap, Body |
| POST | `nj/dispatch` | getPanelSensorAdjust | HeaderMap, Body |
| POST | `nj/dispatch` | getPanelTempLimit | HeaderMap, Body |
| POST | `nj/dispatch` | getRadarSwitch | HeaderMap, Body |
| POST | `nj/dispatch` | getRcBrands | HeaderMap, Body |
| POST | `nj/dispatch` | getRcCodes | HeaderMap, Body |
| POST | `nj/dispatch` | getRcModels | HeaderMap, Body |
| POST | `nj/dispatch` | getVoicePanelConfig | HeaderMap, Body |
| POST | `nj/dispatch` | getVoicePanelRoomPermission | HeaderMap, Body |
| POST | `nj/dispatch` | getWaterPanelMemory | HeaderMap, Body |
| POST | `nj/dispatch` | operationEzCamera | HeaderMap, Body |
| POST | `nj/dispatch` | pullCCUInfo | HeaderMap, Body |
| POST | `nj/dispatch` | queryCustomPanelRelayStatus | HeaderMap, Body |
| POST | `nj/dispatch` | queryHostByQrcode | HeaderMap, Body |
| POST | `nj/dispatch` | queryOther | HeaderMap, Body |
| POST | `nj/dispatch` | queryRemoteOpenEnable | HeaderMap, Body |
| POST | `nj/dispatch` | querySyncVpTaskState | HeaderMap, Body |
| POST | `nj/dispatch` | replaceDevice | HeaderMap, Body |
| POST | `nj/dispatch` | reqNj | HeaderMap, Body |
| POST | `nj/dispatch` | requestNJApi | HeaderMap, Body |
| POST | `nj/dispatch` | requestNj | HeaderMap, Body |
| POST | `nj/dispatch` | saveRc | HeaderMap, Body |
| POST | `nj/dispatch` | setBackup | HeaderMap, Body |
| POST | `nj/dispatch` | setCustomPanelRelayStatus | HeaderMap, Body |
| POST | `nj/dispatch` | setPaneTheme | HeaderMap, Body |
| POST | `nj/dispatch` | setPanelDevCFG | HeaderMap, Body |
| POST | `nj/dispatch` | setPanelPageCFG | HeaderMap, Body |
| POST | `nj/dispatch` | setPanelSensorAdjust | HeaderMap, Body |
| POST | `nj/dispatch` | setPanelTempLimit | HeaderMap, Body |
| POST | `nj/dispatch` | setRadarSwitch | HeaderMap, Body |
| POST | `nj/dispatch` | setRecovery | HeaderMap, Body |
| POST | `nj/dispatch` | showPanelPage | HeaderMap, Body |
| POST | `nj/dispatch` | startVoicePanelSyncDevice | HeaderMap, Body |
| POST | `nj/dispatch` | stopVoicePanelSyncDevice | HeaderMap, Body |
| POST | `nj/dispatch` | unBindDevice | HeaderMap, Body |
| POST | `nj/dispatch` | unbindMooreDevice | HeaderMap, Body |
| POST | `nj/dispatch` | voicePanelChangeBindPosition | HeaderMap, Body |
| POST | `nj/dispatch` | voicePanelStartBind | HeaderMap, Body |
| POST | `nj/dispatch` | voicePanelStopBind | HeaderMap, Body |
| POST | `nj/dispatch` | voicePanelUnBindDevice | HeaderMap, Body |
| POST | `push/user` | pushRegister | HeaderMap, Body |
| POST | `scene` | addSceneOrMulti | HeaderMap, Body |
| POST | `scene/action` | execScene | HeaderMap, Body |
| POST | `sceneInfo/sort` | sortSceneOrMulti | HeaderMap, Body |
| POST | `user/device` | createUserDevice | HeaderMap, Body |
| POST | `user/device/cardPanel` | bindCardPanelAction | HeaderMap, Body |
| POST | `user/device/dynamic/mode` | setColorTrendsMode | HeaderMap, Body |
| POST | `user/device/group` | createDeviceGroup | HeaderMap, Body |
| POST | `user/device/mixLightTouchPanel` | bindCustomPanelAction | HeaderMap, Body |
| POST | `user/device/mixLightTouchPanel/action` | execCustomPanelAction | HeaderMap, Body |
| POST | `user/device/mixPanel` | bindLightDimmerAction | HeaderMap, Body |
| POST | `user/device/mode` | addUserLightMode | HeaderMap, Body |
| POST | `user/device/remoter/key` | smartSaveKey2Remoter | HeaderMap, Body |
| POST | `user/device/room/sort` | sortUserDeviceInRoom | HeaderMap, Body |
| POST | `user/device/saveAll` | saveAllUserDevice | HeaderMap, Body |
| POST | `user/device/scenePanel` | bindScene | HeaderMap, Body |
| POST | `user/device/scenePanel/action` | execScenePanelAction | HeaderMap, Body |
| POST | `user/device/sort` | sortUserDeviceInArea | HeaderMap, Body |
| POST | `user/frequent` | addFrequent | HeaderMap, Body |
| POST | `user/frequent/sort` | sortFrequent | HeaderMap, Body |
| POST | `user/frequent/sortAuto` | autoSortFrequent | HeaderMap |
| POST | `v2/nj/dispatch` | comReqNjV2 | HeaderMap, Body |
| POST | `v2/nj/dispatch` | getDeviceFirmwareVersionV2 | HeaderMap, Body |
| POST | `v2/opt/dispatch` | reqHost | HeaderMap, Body |
| POST | `v2/user/device/group` | createDeviceGroupV2 | HeaderMap, Body |
| POST | `ys/lock/temp/keys` | addEzOpenLockKey | HeaderMap, Body |
| POST | `ys/token` | getEzToken | HeaderMap, Body |
| PUT | `device/authorizedRooms/{userDeviceId}` | setMooreRoomPermission | HeaderMap, Path, Body |
| PUT | `device/log/{id}` | updateLogState | HeaderMap, Path, Body |
| PUT | `home/area/{areaId}` | updateHomeArea | HeaderMap, Path, Body |
| PUT | `home/makeOver/{homeOverId}` | checkHomeMakeOver | HeaderMap, Path, Body |
| PUT | `home/room/{roomId}` | updateHomeRoom | HeaderMap, Path, Body |
| PUT | `home/user/{HUID}` | checkHomeUserInvite | HeaderMap, Path, Body |
| PUT | `home/{homeId}` | updateHome | HeaderMap, Path, Body |
| PUT | `moore/unbind/device` | unauthDevice | HeaderMap, Body |
| PUT | `push/user` | pushUnRegister | HeaderMap, Body |
| PUT | `scene/{sceneId}` | updateSceneOrMulti | HeaderMap, Body, Path |
| PUT | `sceneInfo/{sceneId}` | updateSceneOrMulti | HeaderMap, Body, Path |
| PUT | `user/device/cache/{userDeviceId}` | setDeviceCacheInfo | HeaderMap, Path, Body |
| PUT | `user/device/doorLock/{id}` | modifyLockKeyName | HeaderMap, Path, Body |
| PUT | `user/device/group/{userDeviceId}` | editDeviceGroup | HeaderMap, Body, Path |
| PUT | `user/device/mode/{id}` | editUserLightMode | HeaderMap, Body, Path |
| PUT | `user/device/remoter/key/{id}` | smartUpdateKey2Remoter | HeaderMap, Body, Path |
| PUT | `user/device/voicePanel/{id}` | editVoicePanelBindDeviceName | HeaderMap, Path, Body |
| PUT | `user/device/{userDeviceId}` | saveUserDevice | HeaderMap, Path, Body |
| PUT | `v2/user/device/group/{userDeviceId}` | editDeviceGroupV2 | HeaderMap, Body, Path |
| PUT | `ys/lock/temp/keys` | deleteEzOpenLockKey | HeaderMap, Body |