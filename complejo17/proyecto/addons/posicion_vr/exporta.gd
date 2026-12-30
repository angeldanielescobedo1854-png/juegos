@tool
extends EditorPlugin
## Al exportar para Android anade ARCore y el permiso de camara. La clase Java la copia tools/exporta.sh en la plantilla.
class Anade extends EditorExportPlugin:
	func _get_name() -> String: return "PosicionVR"
	func _supports_platform(p: EditorExportPlatform) -> bool: return p is EditorExportPlatformAndroid
	func _get_android_dependencies(_p: EditorExportPlatform, _d: bool) -> PackedStringArray: return ["com.google.ar:core:1.48.0"]
	func _get_android_manifest_element_contents(_p: EditorExportPlatform, _d: bool) -> String:
		return '<uses-permission android:name="android.permission.CAMERA" />\n<uses-feature android:name="android.hardware.camera" android:required="false" />\n<uses-feature android:name="android.hardware.camera.autofocus" android:required="false" />\n<uses-feature android:name="android.hardware.camera.ar" android:required="false" />\n'
	func _get_android_manifest_application_element_contents(_p: EditorExportPlatform, _d: bool) -> String:
		return '<meta-data android:name="com.google.ar.core" android:value="optional" />\n<meta-data android:name="org.godotengine.plugin.v2.PosicionVR" android:value="com.complejo17.posicion.PosicionVR" />\n'
var _a := Anade.new()
func _enter_tree() -> void: add_export_plugin(_a)
func _exit_tree() -> void: remove_export_plugin(_a)
