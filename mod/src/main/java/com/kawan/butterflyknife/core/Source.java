package com.kawan.butterflyknife.core;

import java.io.IOException;
import java.io.InputStream;
import java.util.List;

/** De onde vem os arquivos de dados: pacotes de recursos no jogo, pasta no visualizador. */
public interface Source {
    InputStream open(String path) throws IOException;
    /** Todas as copias do arquivo, da base ate o pacote de maior prioridade. */
    List<InputStream> openAll(String path) throws IOException;
}