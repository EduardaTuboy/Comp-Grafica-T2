import glfw
from OpenGL.GL import *
import numpy as np
import glm
import math
from numpy import random
from PIL import Image
from shader_s import Shader

glfw.init()
glfw.window_hint(glfw.VISIBLE, glfw.FALSE)

altura = 700
largura = 700

# Valores hardcoded do pivô da lua
PIVO_DA_LUA_X = 7
PIVO_DA_LUA_Y = -27.5
PIVO_DA_LUA_Z = 0

window = glfw.create_window(largura, altura, "Programa", None, None)

if (window == None):
    print("Failed to create GLFW window")
    glfwTerminate()
    
glfw.make_context_current(window)

ourShader = Shader("vertex_shader.vs", "fragment_shader.fs")
ourShader.use()

program = ourShader.getProgram()

"""
----------------------------------------------
CARREGANDO OBJETOS (modelo e texturas)
----------------------------------------------
"""

glEnable(GL_TEXTURE_2D)
glHint(GL_LINE_SMOOTH_HINT, GL_DONT_CARE)
glEnable( GL_BLEND )
glBlendFunc( GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA )
glEnable(GL_LINE_SMOOTH)

global vertices_list
vertices_list = []    
global textures_coord_list
textures_coord_list = []


def load_model_from_file(filename):
    """Loads a Wavefront OBJ file. """
    objects = {}
    vertices = []
    texture_coords = []
    faces = []

    material = None

    # Abre o arquivo obj para leitura
    for line in open(filename, "r"): # Para cada linha do arquivo .obj
        if line.startswith('#'): continue 
        values = line.split() 
        if not values: continue

        # Recuperando vertices
        if values[0] == 'v':
            vertices.append(values[1:4])

        # Recuperando coordenadas de textura
        elif values[0] == 'vt':
            texture_coords.append(values[1:3])

        # Recuperando faces 
        elif values[0] in ('usemtl', 'usemat'):
            material = values[1]
        elif values[0] == 'f':
            face = []
            face_texture = []
            for v in values[1:]:
                w = v.split('/')
                face.append(int(w[0]))
                if len(w) >= 2 and len(w[1]) > 0:
                    face_texture.append(int(w[1]))
                else:
                    face_texture.append(0)

            faces.append((face, face_texture, material))

    model = {}
    model['vertices'] = vertices
    model['texture'] = texture_coords
    model['faces'] = faces

    return model

def load_texture_from_file(texture_id, img_textura):
    glBindTexture(GL_TEXTURE_2D, texture_id)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    img = Image.open(img_textura)
    img = img.convert("RGB")
    img_width = img.size[0]
    img_height = img.size[1]
    image_data = img.tobytes("raw", "RGB", 0, -1)
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGB, img_width, img_height, 0, GL_RGB, GL_UNSIGNED_BYTE, image_data)

def circular_sliding_window_of_three(arr):
    if len(arr) == 3:
        return arr
    circular_arr = arr + [arr[0]]
    result = []
    for i in range(len(circular_arr) - 2):
        result.extend(circular_arr[i:i+3])
    return result

global_texture_id = 0

def load_obj_and_texture(objFile, texturesList):
    global global_texture_id
    modelo = load_model_from_file(objFile)
    
    verticeInicial = len(vertices_list)
    print('Processando modelo {}. Vertice inicial: {}'.format(objFile, len(vertices_list)))
    
    faces_visited = []
    for face in modelo['faces']:
        if face[2] not in faces_visited:
            faces_visited.append(face[2])
        for vertice_id in circular_sliding_window_of_three(face[0]):
            vertices_list.append(modelo['vertices'][vertice_id - 1])
        for texture_id in circular_sliding_window_of_three(face[1]):
            textures_coord_list.append(modelo['texture'][texture_id - 1])
        
    verticeFinal = len(vertices_list)
    print('Processando modelo {}. Vertice final: {}'.format(objFile, len(vertices_list)))
    
    # Salva o ID da primeira textura deste objeto
    meu_texture_id = global_texture_id
    
    # carrega as texturas e garante que o ID nunca se repita
    for img in texturesList:
        load_texture_from_file(global_texture_id, img)
        global_texture_id += 1 # Incrementa para o próximo
    
    # Retorna também o ID da textura
    return verticeInicial, verticeFinal - verticeInicial, meu_texture_id

"""
----------------------------------------------
CARREGANDO CADA MODELO
----------------------------------------------
"""
# ini = vértice inicial, qtd = quantidade de vértices, tex = id da textura

# Carregando a Lua (chão do lado externo)
ini_moon, qtd_moon, tex_moon = load_obj_and_texture(
    'objetos/moon2/Moon2K.obj', 
    ['objetos/moon2/Bump_2K.png', 'objetos/moon2/Diffuse_2K.png']
)

# Carregando a Nave (ambiente interno)
ini_nave, qtd_nave, tex_nave = load_obj_and_texture(
    'objetos/nave/Fighter75.obj', 
    ['objetos/nave/Fighter75_BaseColor.jpg', 'objetos/nave/Fighter75_Metalness.jpg','objetos/nave/Fighter75_Roughness.jpg']
)

# Carregando a Mochila dentro da nave
ini_backpack, qtd_backpack, tex_backpack = load_obj_and_texture(
    'objetos/backpack/backpack.obj', 
    ['objetos/backpack/backpack_BaseColor.png']
)

# Carregando a Arma dentro da nave
ini_weapon, qtd_weapon, tex_weapon = load_obj_and_texture(
    'objetos/weapon/tripo_convert_ef3415fa-42a0-4d1e-8d2e-6b770105ea30.obj', 
    ['objetos/weapon/tripo_image_ef3415fa-42a0-4d1e-8d2e-6b770105ea30_0.jpg']
)

# Carregando o Capacete dentro da nave
ini_helmet, qtd_helmet, tex_helmet = load_obj_and_texture(
    'objetos/helmet/helmet.obj', 
    ['objetos/helmet/texture_diffuse.png']
)

# Carregando o Sol no ambiente externo
ini_skybox, qtd_skybox, tex_skybox = load_obj_and_texture(
    'objetos/sun/13913_Sun_v2_l3.obj', 
    ['objetos/sun/Skybox_texture.png']
)

# Carregando o Sol no ambiente externo
ini_sun, qtd_sun, tex_sun = load_obj_and_texture(
    'objetos/sun/13913_Sun_v2_l3.obj', 
    ['objetos/sun/13913_Sun_diff.jpg']
)

# Carregando o Cachorro no ambiente externo
ini_dog, qtd_dog, tex_dog = load_obj_and_texture(
    'objetos/dog/Corgi-2018-obj.obj', 
    ['objetos/dog/Korgi_diffuseOriginal.png']
)

# Carregando o Space Rover no ambiente externo
ini_rover, qtd_rover, tex_rover = load_obj_and_texture(
    'objetos/rover/quadruped_sci_fi_robo_0522103827_texture.obj', 
    ['objetos/rover/quadruped_sci_fi_robo_0522103827_texture.png']
)
# Mexer com o cachorro e o capacete ao mesmo tempo
def desenha_com_matriz(mat_model, textureId, v_inicial, q_vertices):
    loc_model = glGetUniformLocation(program, "model")
    glUniformMatrix4fv(loc_model, 1, GL_TRUE, np.array(mat_model))

    glBindTexture(GL_TEXTURE_2D, textureId)
    glDrawArrays(GL_TRIANGLES, v_inicial, q_vertices)

def desenha(anglex,angley,anglez, r_x, r_y, r_z, t_x, t_y, t_z, s_x, s_y, s_z, textureId, v_inicial, q_vertices):
    
    mat_model = model(anglex,angley,anglez, r_x, r_y, r_z, t_x, t_y, t_z, s_x, s_y, s_z)
    loc_model = glGetUniformLocation(program, "model")
    glUniformMatrix4fv(loc_model, 1, GL_TRUE, mat_model)
           
    # Define id da textura do modelo
    glBindTexture(GL_TEXTURE_2D, textureId)
    
    # Desenha o modelo
    glDrawArrays(GL_TRIANGLES, v_inicial, q_vertices)

buffer_VBO = glGenBuffers(2)

vertices = np.zeros(len(vertices_list), [("position", np.float32, 3)])
vertices['position'] = vertices_list

# Upload data
glBindBuffer(GL_ARRAY_BUFFER, buffer_VBO[0])
glBufferData(GL_ARRAY_BUFFER, vertices.nbytes, vertices, GL_STATIC_DRAW)
stride = vertices.strides[0]
offset = ctypes.c_void_p(0)
loc_vertices = glGetAttribLocation(program, "position")
glEnableVertexAttribArray(loc_vertices)
glVertexAttribPointer(loc_vertices, 3, GL_FLOAT, False, stride, offset)

textures = np.zeros(len(textures_coord_list), [("position", np.float32, 2)]) # duas coordenadas
textures['position'] = textures_coord_list


# Upload data
glBindBuffer(GL_ARRAY_BUFFER, buffer_VBO[1])
glBufferData(GL_ARRAY_BUFFER, textures.nbytes, textures, GL_STATIC_DRAW)
stride = textures.strides[0]
offset = ctypes.c_void_p(0)
loc_texture_coord = glGetAttribLocation(program, "texture_coord")
glEnableVertexAttribArray(loc_texture_coord)
glVertexAttribPointer(loc_texture_coord, 2, GL_FLOAT, False, stride, offset)

"""
----------------------------------------------
EVENTOS DO MOUSE E CÂMERA
----------------------------------------------
"""

# camera
cameraPos   = glm.vec3(0.0, 0.0, 0.0)
cameraFront = glm.vec3(1.0, 0.0, 0.0)
cameraUp    = glm.vec3(0.0, 1.0, 0.0)

firstMouse = True
yaw   = 0	# ajustes para a câmera e mouse
pitch =  0.0
lastX =  largura / 2.0
lastY =  altura / 2.0
fov   =  45.0

# timing
deltaTime = 0.0	# tempo entre ultimo frame e atual
lastFrame = 0.0
wireframe_mode = False

def key_event(window, key, scancode, action, mods):
    global cameraPos, cameraFront, cameraUp, decolagemx, giraLaika, decolagemy, decolagemz, sizesun
    global wireframe_mode
    if key == glfw.KEY_ESCAPE and action == glfw.PRESS:
        glfw.set_window_should_close(window, True)
    
    cameraSpeed = 20 * deltaTime
    if key == glfw.KEY_W and (action == glfw.PRESS or action == glfw.REPEAT):
        cameraPos += cameraSpeed * cameraFront
    
    if key == glfw.KEY_S and (action == glfw.PRESS or action == glfw.REPEAT):
        cameraPos -= cameraSpeed * cameraFront
    
    if key == glfw.KEY_A and (action == glfw.PRESS or action == glfw.REPEAT):
        cameraPos -= glm.normalize(glm.cross(cameraFront, cameraUp)) * cameraSpeed
        
    if key == glfw.KEY_D and (action == glfw.PRESS or action == glfw.REPEAT):
        cameraPos += glm.normalize(glm.cross(cameraFront, cameraUp)) * cameraSpeed

    # Limites para que a câmera não saia da skybox e não entre na lua

    RAIO_MAXIMO_SKYBOX = 48 
    RAIO_MINIMO_LUA = 27
    
    # Posição do centro da lua na cena
    CENTRO_LUA = glm.vec3(PIVO_DA_LUA_X, PIVO_DA_LUA_Y, PIVO_DA_LUA_Z)

    # Restrinção da Lua
    vetor_distancia_lua = cameraPos - CENTRO_LUA
    distancia_LUA = glm.length(vetor_distancia_lua)

    if distancia_LUA > 0 and distancia_LUA < RAIO_MINIMO_LUA:
        # Acha a direção de saída (do centro da lua para fora)
        direcao_saida = glm.normalize(vetor_distancia_lua)
        
        # Posiciona a câmera na borda esférica da lua
        cameraPos = CENTRO_LUA + (direcao_saida * RAIO_MINIMO_LUA)

    # Restrinção Skybox
    distancia_skybox = glm.length(cameraPos)
    
    if distancia_skybox > 0 and distancia_skybox > RAIO_MAXIMO_SKYBOX:
        # Empurra a câmera de volta para o limite da skybox em direção à origem
        cameraPos = glm.normalize(cameraPos) * RAIO_MAXIMO_SKYBOX

    # Movimentações dos objetos

    # Decolagem da nave
    if key == glfw.KEY_G and (action == glfw.PRESS or action == glfw.REPEAT):
        decolagemx += 1
    if key == glfw.KEY_H and (action == glfw.PRESS or action == glfw.REPEAT):
        decolagemx -= 1
    if key == glfw.KEY_Y and (action == glfw.PRESS or action == glfw.REPEAT):
        decolagemy += 1
    if key == glfw.KEY_U and (action == glfw.PRESS or action == glfw.REPEAT):
        decolagemy -= 1
    if key == glfw.KEY_V and (action == glfw.PRESS or action == glfw.REPEAT):
        decolagemz += 1
    if key == glfw.KEY_B and (action == glfw.PRESS or action == glfw.REPEAT):
        decolagemz -= 1

    # Laika Girando
    if key == glfw.KEY_J and (action == glfw.PRESS or action == glfw.REPEAT):
        giraLaika += 2
    if key == glfw.KEY_K and (action == glfw.PRESS or action == glfw.REPEAT):
        giraLaika -= 2

    # Sol aumentando/diminuindo
    if key == glfw.KEY_Z and (action == glfw.PRESS or action == glfw.REPEAT):
        sizesun += 0.001
    if key == glfw.KEY_X and (action == glfw.PRESS or action == glfw.REPEAT):
        sizesun -= 0.001

    # Reset para posições iniciais
    if key == glfw.KEY_R and (action == glfw.PRESS or action == glfw.REPEAT):
        decolagemx = 0
        decolagemy = 0
        decolagemz = 0
        giraLaika = 0
        sizesun = 0
    
    # Mostrar / esconder malha
    if key == glfw.KEY_P and action == glfw.PRESS:
        wireframe_mode = not wireframe_mode

        if wireframe_mode:
            glPolygonMode(GL_FRONT_AND_BACK, GL_LINE)
        else:
            glPolygonMode(GL_FRONT_AND_BACK, GL_FILL)

def framebuffer_size_callback(window, largura, altura):

    # Ajusta altura e largura da janela
    glViewport(0, 0, largura, altura)

def mouse_callback(window, xpos, ypos):
    global cameraFront, lastX, lastY, firstMouse, yaw, pitch
   
    if (firstMouse):

        lastX = xpos
        lastY = ypos
        firstMouse = False

    xoffset = xpos - lastX
    yoffset = lastY - ypos # reversed since y-coordinates go from bottom to top
    lastX = xpos
    lastY = ypos

    sensitivity = 0.1 # change this value to your liking
    xoffset *= sensitivity
    yoffset *= sensitivity

    yaw += xoffset
    pitch += yoffset

    # make sure that when pitch is out of bounds, screen doesn't get flipped
    if (pitch > 89.0):
        pitch = 89.0
    if (pitch < -89.0):
        pitch = -89.0

    front = glm.vec3()
    front.x = glm.cos(glm.radians(yaw)) * glm.cos(glm.radians(pitch))
    front.y = glm.sin(glm.radians(pitch))
    front.z = glm.sin(glm.radians(yaw)) * glm.cos(glm.radians(pitch))
    cameraFront = glm.normalize(front)

def scroll_callback(window, xoffset, yoffset):
    global fov

    fov -= yoffset
    if (fov < 1.0):
        fov = 1.0
    if (fov > 45.0):
        fov = 45.0
    
glfw.set_key_callback(window,key_event)
glfw.set_framebuffer_size_callback(window, framebuffer_size_callback)
glfw.set_cursor_pos_callback(window, mouse_callback)
glfw.set_scroll_callback(window, scroll_callback)
glfw.set_input_mode(window, glfw.CURSOR, glfw.CURSOR_DISABLED)

"""
----------------------------------------------
MATRIZES MODEL, VIEW E PROJECTION
----------------------------------------------
"""

def model(anglex, angley, anglez, r_x, r_y, r_z, t_x, t_y, t_z, s_x, s_y, s_z):
    
    anglex = math.radians(anglex)
    angley = math.radians(angley)
    anglez = math.radians(anglez)
    
    matrix_transform = glm.mat4(1.0) # instanciando uma matriz identidade
       
    # aplicando translacao (terceira operação a ser executada)
    matrix_transform = glm.translate(matrix_transform, glm.vec3(t_x, t_y, t_z))    
    
    # aplicando rotacao (segunda operação a ser executada)
    if anglex!=0:
        matrix_transform = glm.rotate(matrix_transform, anglex, glm.vec3(r_x, 0, 0))
    if angley!=0:
        matrix_transform = glm.rotate(matrix_transform, angley, glm.vec3(0, r_y, 0))
    if anglez!=0:
        matrix_transform = glm.rotate(matrix_transform, anglez, glm.vec3(0, 0, r_z))
    
    # aplicando escala (primeira operação a ser executada)
    matrix_transform = glm.scale(matrix_transform, glm.vec3(s_x, s_y, s_z))
    
    matrix_transform = np.array(matrix_transform)
    
    return matrix_transform

def view():
    global cameraPos, cameraFront, cameraUp
    mat_view = glm.lookAt(cameraPos, cameraPos + cameraFront, cameraUp);
    mat_view = np.array(mat_view)
    return mat_view

def projection():
    global altura, largura
    # perspective parameters: fovy, aspect, near, far
    mat_projection = glm.perspective(glm.radians(fov), largura/altura, 0.1, 100.0)
    mat_projection = np.array(mat_projection)    
    return mat_projection

glfw.show_window(window)

"""
----------------------------------------------
LOOP PRINCIPAL
----------------------------------------------
"""
glEnable(GL_DEPTH_TEST) ### importante para 3D
decolagemx = 0
giraLaika = 0
decolagemy = 0
decolagemz = 0
ajustex = 0
ajustey = 0
ajustez = 0
sizesun = 0

while not glfw.window_should_close(window):

    currentFrame = glfw.get_time()
    deltaTime = currentFrame - lastFrame
    lastFrame = currentFrame

    glfw.poll_events() 
       
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glClearColor(1.0, 1.0, 1.0, 1.0)
    
    # Desenha os objetos
    desenha(-90, 0, 0, 1, 0, 0, PIVO_DA_LUA_X, PIVO_DA_LUA_Y, PIVO_DA_LUA_Z, 15, 15, 15, tex_moon, ini_moon, qtd_moon) 
    desenha(0, 0, 0, 0, 0, 0, 3+decolagemx, -2.8+decolagemy, 0.3 +decolagemz, 4, 4, 4, tex_nave, ini_nave, qtd_nave) 
    desenha(0, -90, 0, 0, 1, 0, 6+decolagemx, -1+decolagemy, -0.7+decolagemz, 0.4, 0.4, 0.4, tex_backpack, ini_backpack, qtd_backpack) 
    desenha(0,0,0, 0, 0, 0, 9+decolagemx, 0+decolagemy, 0.3+ decolagemz, 1, 1, 1, tex_weapon, ini_weapon, qtd_weapon) 
    desenha(0,225,0, 0, 1, 0, 4+decolagemx, -3+decolagemy, 1+decolagemz, 1, 1, 1, tex_helmet, ini_helmet, qtd_helmet) 
    desenha(0, 0, 0, 0, 0, 0, 0, 0, 0, 0.1, 0.1, 0.1, tex_skybox, ini_skybox, qtd_skybox) 
    desenha(0,0, 0, 0, 0, 0, 0, 0, 38, 0.01+sizesun, 0.01+sizesun, 0.01+sizesun, tex_sun, ini_sun, qtd_sun) 
    desenha(-30,0,0, 1, 0, 0, 7, -4, -12, 1, 1, 1, tex_rover, ini_rover, qtd_rover) 
    
    # Matriz do cachorro é diferente pois rotação unificada é bem difícil
    mat_dog = glm.mat4(1.0)
    mat_dog = glm.translate(mat_dog, glm.vec3(5, -0.5, 7))
    mat_dog = glm.rotate(mat_dog, math.radians(225), glm.vec3(0, 1, 0))
    mat_dog = glm.rotate(mat_dog, math.radians(giraLaika), glm.vec3(1, 1, 1))
    mat_dog = glm.scale(mat_dog, glm.vec3(0.0065, 0.0065, 0.0065))
    desenha_com_matriz(mat_dog, tex_dog, ini_dog, qtd_dog)

    # Capacete relativo ao cachorro
    mat_helmet = glm.mat4(mat_dog)
    mat_helmet = glm.translate(mat_helmet, glm.vec3(13, -108.3, -16.23))
    mat_helmet = glm.rotate(mat_helmet, math.radians(-21+28+10), glm.vec3(1, 0, 0))
    mat_helmet = glm.rotate(mat_helmet, math.radians(-132-228), glm.vec3(0, 1, 0))
    mat_helmet = glm.rotate(mat_helmet, math.radians(19-16), glm.vec3(0, 0, 1))
    mat_helmet = glm.scale(mat_helmet, glm.vec3(153.85, 153.85, 153.85))
    desenha_com_matriz(mat_helmet, tex_helmet, ini_helmet, qtd_helmet)

    mat_view = view()
    loc_view = glGetUniformLocation(program, "view")
    glUniformMatrix4fv(loc_view, 1, GL_TRUE, mat_view)

    mat_projection = projection()
    loc_projection = glGetUniformLocation(program, "projection")
    glUniformMatrix4fv(loc_projection, 1, GL_TRUE, mat_projection)    
    glfw.swap_buffers(window)

glfw.terminate()