<?php
// Recibe el formulario de contacto de cuboparkcr.com y lo envía por correo.
// Buzón que recibe las solicitudes del formulario.
$TO = 'info@cuboparkcr.com';
$FROM = 'info@cuboparkcr.com'; // buzón existente del dominio (Hostinger exige un remitente del propio dominio)

header('Content-Type: application/json; charset=utf-8');
header('X-Robots-Tag: noindex');

if ($_SERVER['REQUEST_METHOD'] !== 'POST') { http_response_code(405); echo json_encode(['ok' => false]); exit; }
if (!empty($_POST['web'])) { echo json_encode(['ok' => true]); exit; } // trampa anti-spam (campo oculto)
// Segunda trampa: los robots envían el formulario en menos de 3 segundos.
$ts = isset($_POST['ts']) ? (int)$_POST['ts'] : 0;
if ($ts > 0 && (time() * 1000 - $ts) < 3000) { echo json_encode(['ok' => true]); exit; }

function clean($k, $max = 500) {
  $v = isset($_POST[$k]) ? trim((string)$_POST[$k]) : '';
  $v = str_replace(["\r", "\n"], ' ', $v);
  return mb_substr(strip_tags($v), 0, $max);
}
$nombre   = clean('nombre', 120);
$empresa  = clean('empresa', 120);
$correo   = clean('correo', 160);
$telefono = clean('telefono', 40);
$interes  = clean('interes', 40);
$tipos    = ['info' => 'Solicitar información', 'visita' => 'Solicitar visita', 'alquiler' => 'Condiciones de alquiler'];
$tipo     = $tipos[clean('tipo', 20)] ?? 'Solicitar información';
$idioma   = clean('idioma', 2);
$fecha    = clean('fecha', 20);
$hora     = clean('hora', 20);
$mensaje  = isset($_POST['mensaje']) ? mb_substr(strip_tags(trim((string)$_POST['mensaje'])), 0, 3000) : '';

if ($nombre === '' || $telefono === '' || !filter_var($correo, FILTER_VALIDATE_EMAIL)) {
  http_response_code(422); echo json_encode(['ok' => false]); exit;
}

// ---------- Ficha técnica para el cliente ----------
// Al recibir el formulario se envía al correo del visitante la ficha técnica en PDF de la propiedad elegida
// (o el portafolio con las cinco fincas). Archivos generados con tools/fichas/build_fichas.py.
$lang = $idioma === 'en' ? 'en' : 'es';
$MAP = [
  'ib4' => ['ficha-ffm-ib-4', 'FFM-IB-4', ['es' => 'Terreno con casa existente', 'en' => 'Land with existing house'], '/lotes/ffm-ib-4/', '/en/lots/ffm-ib-4/', 'plano-catastrado-ffm-ib-4.pdf'],
  'bodega' => ['ficha-ffm-ib-5', 'FFM-IB-5', ['es' => 'Bodega industrial', 'en' => 'Industrial warehouse'], '/bodega/', '/en/warehouse/', 'plano-catastrado-ffm-ib-5.pdf'],
  'ib6' => ['ficha-ffm-ib-6', 'FFM-IB-6', ['es' => 'Lote industrial', 'en' => 'Industrial lot'], '/lotes/ffm-ib-6/', '/en/lots/ffm-ib-6/', 'plano-catastrado-ffm-ib-6.pdf'],
  'ib7' => ['ficha-ffm-ib-7', 'FFM-IB-7', ['es' => 'Lote industrial', 'en' => 'Industrial lot'], '/lotes/ffm-ib-7/', '/en/lots/ffm-ib-7/', 'plano-catastrado-ffm-ib-7.pdf'],
  'ib8' => ['ficha-ffm-ib-8', 'FFM-IB-8', ['es' => 'Lote industrial', 'en' => 'Industrial lot'], '/lotes/ffm-ib-8/', '/en/lots/ffm-ib-8/', 'plano-catastrado-ffm-ib-8.pdf'],
];
$key = $interes === 'bodega-alquiler' ? 'bodega' : $interes;
$sel = $MAP[$key] ?? null;
$file = $sel ? $sel[0] . '-' . $lang . '.pdf' : 'cubo-park-fichas-' . $lang . '.pdf';
$path = __DIR__ . '/fichas/' . $file;
$fichaEnviada = false;

// Límite anti-abuso: máximo 4 fichas por hora desde la misma conexión y 2 por día al mismo correo.
function rl_ok($id, $max, $secs) {
  $f = sys_get_temp_dir() . '/cubopark_rl_' . md5($id);
  $now = time(); $hits = [];
  if (is_file($f)) { $hits = array_filter(explode(',', (string)@file_get_contents($f)), function ($t) use ($now, $secs) { return $t !== '' && ($now - (int)$t) < $secs; }); }
  if (count($hits) >= $max) return false;
  $hits[] = $now; @file_put_contents($f, implode(',', $hits)); return true;
}
$ip = $_SERVER['REMOTE_ADDR'] ?? '0';
if (is_file($path) && rl_ok('ip:' . $ip, 4, 3600) && rl_ok('mail:' . strtolower($correo), 2, 86400)) {
  $es = $lang === 'es';
  $nom = htmlspecialchars($nombre, ENT_QUOTES, 'UTF-8');
  $prop = $sel ? $sel[1] . ' · ' . $sel[2][$lang] : ($es ? 'las cinco fincas de Cubo Park' : 'all five Cubo Park lots');
  $site = 'https://cuboparkcr.com';
  $url = $sel ? $site . ($es ? $sel[3] : $sel[4]) : $site . ($es ? '/disponibilidad/' : '/en/availability/');
  $wa = 'https://wa.me/50685177962';
  $subj = $es ? 'Ficha técnica · ' . $prop . ' · Cubo Park' : 'Technical sheet · ' . $prop . ' · Cubo Park';
  $intro = $es ? "Gracias por su interés en <b>$prop</b>. Le adjuntamos la ficha técnica en PDF con las áreas, el precio, la ubicación en el condominio y el plano catastrado."
               : "Thank you for your interest in <b>$prop</b>. Attached is the technical sheet (PDF) with the areas, price, location in the condominium and the cadastral survey.";
  $next = $es ? 'Para coordinar una visita o resolver cualquier duda, responda este correo o escríbanos por WhatsApp.'
              : 'To arrange a visit or ask any questions, reply to this email or message us on WhatsApp.';
  $btn1 = $es ? 'Ver la ficha en línea' : 'View online details';
  $btn2 = $es ? 'Escribir por WhatsApp' : 'Message on WhatsApp';
  $plan = $sel ? '<p style="margin:18px 0 0;font-size:13px;color:#6b6663">' . ($es ? 'Plano catastrado en PDF: ' : 'Cadastral survey (PDF): ') . '<a href="' . $site . '/docs/' . $sel[5] . '" style="color:#A0151F">' . $site . '/docs/' . $sel[5] . '</a></p>' : '';
  $legal = $es ? 'Precios en USD, sujetos a cambio sin previo aviso. Información de referencia; no constituye una oferta vinculante.' : 'Prices in USD, subject to change without notice. For reference only; not a binding offer.';
  $hello = $es ? "Hola, $nom:" : "Hello $nom,";
  $html = '<!doctype html><html><body style="margin:0;background:#F7F3F0;font-family:Arial,Helvetica,sans-serif;color:#292929">'
    . '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#F7F3F0"><tr><td align="center" style="padding:28px 12px">'
    . '<table role="presentation" width="600" cellpadding="0" cellspacing="0" style="max-width:600px;width:100%;background:#ffffff">'
    . '<tr><td style="background:#171515;padding:22px 28px"><img src="' . $site . '/img/word-white.png" width="180" height="23" alt="Cubo Park" style="display:block;border:0"></td></tr>'
    . '<tr><td style="padding:32px 28px 8px;font-size:15px;line-height:1.6">'
    . '<p style="margin:0 0 14px">' . $hello . '</p><p style="margin:0 0 14px">' . $intro . '</p><p style="margin:0 0 22px">' . $next . '</p>'
    . '<a href="' . $url . '" style="display:inline-block;background:#A0151F;color:#ffffff;text-decoration:none;padding:13px 22px;font-size:13px;letter-spacing:1px;text-transform:uppercase">' . $btn1 . '</a> '
    . '<a href="' . $wa . '" style="display:inline-block;border:1px solid #292929;color:#292929;text-decoration:none;padding:12px 22px;font-size:13px;letter-spacing:1px;text-transform:uppercase;margin-top:8px">' . $btn2 . '</a>'
    . $plan . '</td></tr>'
    . '<tr><td style="padding:24px 28px 30px;font-size:12px;line-height:1.6;color:#6b6663;border-top:1px solid #eee">'
    . 'Cubo Park Condominio · Calle Potrerillos, San Rafael, Alajuela, Costa Rica<br>WhatsApp +506 8517-7962 · <a href="mailto:info@cuboparkcr.com" style="color:#6b6663">info@cuboparkcr.com</a> · <a href="' . $site . '" style="color:#6b6663">cuboparkcr.com</a><br><br>' . $legal
    . '</td></tr></table></td></tr></table></body></html>';
  $text = $hello . "\n\n" . strip_tags($intro) . "\n\n" . $next . "\n\n" . $btn1 . ': ' . $url . "\nWhatsApp: +506 8517-7962\n\nCubo Park Condominio · cuboparkcr.com\n" . $legal . "\n";

  $b1 = '=_cp_mixed_' . md5(uniqid('', true)); $b2 = '=_cp_alt_' . md5(uniqid('', true));
  $body = "--$b1\r\nContent-Type: multipart/alternative; boundary=\"$b2\"\r\n\r\n"
    . "--$b2\r\nContent-Type: text/plain; charset=UTF-8\r\nContent-Transfer-Encoding: base64\r\n\r\n" . chunk_split(base64_encode($text))
    . "--$b2\r\nContent-Type: text/html; charset=UTF-8\r\nContent-Transfer-Encoding: base64\r\n\r\n" . chunk_split(base64_encode($html))
    . "--$b2--\r\n"
    . "--$b1\r\nContent-Type: application/pdf; name=\"$file\"\r\nContent-Transfer-Encoding: base64\r\nContent-Disposition: attachment; filename=\"$file\"\r\n\r\n"
    . chunk_split(base64_encode(file_get_contents($path))) . "--$b1--\r\n";
  $h2 = ['MIME-Version: 1.0', 'From: Cubo Park <' . $FROM . '>', 'Reply-To: Cubo Park <' . $TO . '>', 'Content-Type: multipart/mixed; boundary="' . $b1 . '"'];
  $fichaEnviada = @mail($correo, '=?UTF-8?B?' . base64_encode($subj) . '?=', $body, implode("\r\n", $h2), '-f' . $FROM);
}

$asunto = 'Cubo Park · ' . $tipo . ': ' . $interes . ' · ' . $nombre;
$cuerpo = "Nueva solicitud desde cuboparkcr.com\n\n"
  . "Tipo de solicitud: $tipo\nPropiedad: $interes\nNombre: $nombre\nEmpresa: $empresa\nCorreo: $correo\nTeléfono: $telefono\n" . ($fecha || $hora ? "Visita preferida: $fecha $hora\n" : "") . "Idioma: $idioma\n" . "Ficha técnica enviada al cliente: " . ($fichaEnviada ? "sí ($file)" : "no") . "\n\nMensaje:\n$mensaje\n";
$headers = [
  'From: Cubo Park <' . $FROM . '>',
  'Reply-To: ' . $correo,
  'Content-Type: text/plain; charset=UTF-8',
];
$ok = @mail($TO, '=?UTF-8?B?' . base64_encode($asunto) . '?=', $cuerpo, implode("\r\n", $headers));
if (!$ok) http_response_code(500);
echo json_encode(['ok' => (bool)$ok]);
