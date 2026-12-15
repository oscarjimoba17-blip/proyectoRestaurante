# Manual de usuario — POS Restaurante

## 1. Instalar la aplicación

1. Ubica `POSRestaurante-Setup.exe` y haz doble clic.
2. Sigue los pasos del instalador. La aplicación se instala en tu perfil de Windows, sin pedir permisos de administrador.
3. Al terminar, deja marcada la opción para iniciar POS Restaurante. También puedes abrirla desde el menú Inicio. El acceso directo en el Escritorio se crea solo si se seleccionó esa opción durante la instalación.

### Si Windows bloquea el instalador

Smart App Control puede bloquear esta versión porque no tiene firma digital de un editor verificado. No hay un botón en el aviso para permitirla. La solución para distribuirla correctamente es firmar el instalador y los ejecutables con un certificado de confianza. No desactives Smart App Control sin entender que reduces la protección del equipo; si no reconoces el origen del archivo, no lo ejecutes.

## 2. Abrir y usar el POS en la computadora principal

La computadora donde se instaló el POS funciona como **host** o servidor. En esa computadora:

1. Abre **POS Restaurante**.
2. Se abrirá una ventana de consola y, unos segundos después, el navegador con el sistema. No cierres la consola mientras uses el POS.
3. En el navegador de esa misma computadora, el sistema se abre en `http://127.0.0.1:8000`.

Mantén la computadora encendida y conectada a la red Wi-Fi o cableada del restaurante mientras otras tablets o equipos necesiten usar el POS.

## 3. Conectar tablets y otros equipos

Todos los dispositivos deben estar conectados a la misma red local que el host. En el navegador de cada dispositivo, prueba:

`http://pos-restaurante.local:8000`

Si ese nombre no abre, usa la dirección IP local del host:

1. En el host, abre **Inicio**, escribe `PowerShell` y abre Windows PowerShell.
2. Ejecuta `ipconfig` y presiona Enter.
3. Busca **Dirección IPv4** en el adaptador Wi-Fi o Ethernet que está conectado al router. Suele verse como `192.168.1.25` o `10.0.0.25`.
4. En la tablet u otro equipo, abre `http://` seguido de esa dirección y `:8000`. Por ejemplo: `http://192.168.1.25:8000`.

No uses `127.0.0.1` desde una tablet: esa dirección se refiere a la propia tablet, no a la computadora host.

## 4. Permitir conexiones en la red privada

Si el navegador del host funciona, pero los otros dispositivos no pueden conectarse, revisa el Firewall de Windows:

1. Abre **Seguridad de Windows → Firewall y protección de red → Permitir una aplicación a través del firewall**.
2. Busca POS Restaurante. Permítelo en redes **privadas**.
3. Si no aparece, pide al administrador del equipo que cree una regla de entrada para **TCP, puerto 8000**, únicamente en el perfil de red privada.

No es necesario exponer el puerto a Internet. Los dispositivos invitados o aislados por el router también pueden estar impedidos de comunicarse entre sí.

## 5. Cerrar el POS y conservar los datos

- Para detener el servidor, cierra la ventana de consola de POS Restaurante.
- Los datos del sistema se guardan en `%APPDATA%\POSRestaurante\restaurant_state.json` en el perfil de Windows del host. El archivo se cifra con Windows DPAPI al guardarse.
- El cifrado está vinculado a la cuenta de Windows del host. Para restaurar una copia, usa esa misma cuenta de Windows; conserva copias de seguridad del archivo cifrado.
- El instalador de actualización conserva los datos existentes, incluidas ventas, cierres, cuentas, menú y usuarios. Cierra el POS antes de instalar.
- Los datos se conservan al cerrar la aplicación y al desinstalarla. Para protegerlos, incluye esa carpeta en las copias de seguridad del equipo.
- Si el host se apaga, duerme o pierde la conexión de red, los demás dispositivos dejarán de acceder hasta que vuelva a estar disponible.

## Solución rápida de problemas

- **No abre en el host:** comprueba que la ventana de consola siga abierta y prueba `http://127.0.0.1:8000`.
- **No abre en una tablet:** confirma que ambos equipos usan la misma red, prueba la IP IPv4 del host y revisa el Firewall privado.
- **El nombre `pos-restaurante.local` no funciona:** usa la IP IPv4; algunos routers o dispositivos no resuelven nombres locales `.local`.
- **El puerto está ocupado:** cierra otra instancia de POS Restaurante y vuelve a abrirlo.


## Caja y cierre del dia

1. Cuando cierres una cuenta, confirma el cierre e indica el metodo de pago: efectivo, tarjeta o transferencia. El importe se calcula con los precios de los productos de esa cuenta.
2. Abre **Caja** desde el boton superior para ver las ventas de hoy separadas por metodo de pago.
   En **Clientes activos por cobrar** aparecen las cuentas abiertas de mesas y barra; pulsa **Cobrar** junto a una cuenta para elegir el metodo de pago desde Caja.
3. Al iniciar la jornada, ingresa el fondo inicial de efectivo. Se guarda automaticamente.
4. Para guardar un corte, ingresa el efectivo contado y selecciona **Registrar corte de caja**. El corte guarda las ventas acumuladas hasta ese momento, el total vendido, los montos por metodo de pago y la diferencia entre efectivo esperado y contado.
5. El corte no bloquea la caja: puedes seguir cobrando y registrar otro corte mas tarde. El total vendido es venta bruta; el sistema no calcula utilidad neta porque no registra costos de productos.
6. Al abrir **Caja**, inicia sesión con tu usuario y contraseña. La primera vez, crea el usuario administrador. Ya dentro puedes agregar usuarios de caja y eliminar usuarios existentes; los agregados quedan como cajeros. Solo el administrador puede abrir **Editar menú**. Las contraseñas se guardan como resumen SHA-256, no como texto visible.

El registro de ventas empieza con esta version. Las cuentas que se cerraron antes de instalarla no se incluyen en los reportes de caja porque no existia un historial de pagos.


## Codigos del menu

En **Editar menu** puedes ver y modificar los codigos iniciales de Bocas y Bebidas. Cambia el valor junto al nombre y pulsa **Guardar**. Para agregar un producto al menu, completa el campo opcional **Codigo** junto con nombre y precio. Para agregar un codigo independiente, usa **Agregar codigo** al final de la lista. Los codigos deben ser unicos; los cambios se guardan y se comparten con las pantallas conectadas.


## Agregar productos por codigo

Dentro de una cuenta, usa el campo **Agregar por codigo**. Escribe el codigo y pulsa Enter o **Agregar** para sumar el producto a la orden. Si el codigo corresponde a un grupo (por ejemplo, Gaseosas o Cerveza), el POS abre esa categoria para que selecciones el producto especifico. Los codigos que no coincidan con un producto con precio se deben asociar primero desde **Editar menu**.


## Aviso de voz en cocina

En la pantalla de cocina, pulsa **Activar voz** una vez. El navegador confirmara la activacion. Cuando llegue una comanda nueva, anunciara **Nuevo pedido**, la mesa o barra, el nombre del cliente y los productos con sus cantidades. La activacion se guarda en ese navegador. Mant?n la pantalla de cocina abierta y permite el audio del dispositivo.


## Ajustar el tamano de pantalla

En la esquina inferior derecha aparecen los controles **A-**, porcentaje y **A+**. Usa **A+** para ampliar los botones y textos o **A-** para reducirlos. El porcentaje central restablece el tamano normal (100%). La preferencia se guarda en ese navegador.


## Usar las comandas agrupadas en cocina

- Las cuentas que se envian desde distintas personas de una misma mesa aparecen agrupadas en una tarjeta de esa mesa. Cada bloque conserva el nombre de la persona y la hora en que se envio.
- En cada producto, pulsa **En preparacion** mientras se esta cocinando. Cuando este listo, pulsa **Terminado**: quedara tachado y con una marca verde.
- Cuando todos los productos de una cuenta esten terminados, esa cuenta se quita de las ordenes activas y pasa al historial de cocina.
- Los cambios se guardan y se sincronizan con las otras pantallas conectadas al POS.
