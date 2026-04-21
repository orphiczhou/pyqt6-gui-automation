import axios from 'axios';

/**
 * HTTP Client 封装类
 * 提供 HTTP 请求功能，包含错误处理和调试日志
 */
class HTTPClient {
  /**
   * 创建 HTTPClient 实例
   * @param {string} baseURL - 基础 URL
   */
  constructor(baseURL = '') {
    console.error('🐞 DEBUG: [HTTPClient] 初始化 baseURL:', baseURL);
    this.baseURL = baseURL;
    this.client = axios.create({
      baseURL: this.baseURL,
      timeout: 30000, // 30秒超时
      headers: {
        'Content-Type': 'application/json',
      },
    });
  }

  /**
   * 设置基础 URL
   * @param {string} baseURL - 新的基础 URL
   */
  setBaseURL(baseURL) {
    console.error('🐞 DEBUG: [HTTPClient] 更新 baseURL:', baseURL);
    this.baseURL = baseURL;
    this.client.defaults.baseURL = baseURL;
  }

  /**
   * 设置请求头
   * @param {string} key - 头字段名
   * @param {string} value - 头字段值
   */
  setHeader(key, value) {
    console.error('🐞 DEBUG: [HTTPClient] 设置请求头:', key, value);
    this.client.defaults.headers.common[key] = value;
  }

  /**
   * POST 请求
   * @param {string} endpoint - 端点路径
   * @param {Object} data - 请求数据
   * @param {Object} config - 额外的 axios 配置
   * @returns {Promise<any>} 响应数据
   */
  async post(endpoint, data = {}, config = {}) {
    const url = `${this.baseURL}${endpoint}`;
    console.error('🐞 DEBUG: [HTTPClient] POST 请求:', {
      url,
      data: JSON.stringify(data, null, 2),
    });

    try {
      const response = await this.client.post(endpoint, data, config);
      console.error('🐞 DEBUG: [HTTPClient] POST 响应成功:', {
        status: response.status,
        data: JSON.stringify(response.data, null, 2),
      });
      return response.data;
    } catch (error) {
      console.error('🐞 DEBUG: [HTTPClient] POST 请求失败:', {
        url,
        error: error.message,
        response: error.response?.data,
        status: error.response?.status,
      });
      throw this._handleError(error);
    }
  }

  /**
   * GET 请求
   * @param {string} endpoint - 端点路径
   * @param {Object} params - 查询参数
   * @param {Object} config - 额外的 axios 配置
   * @returns {Promise<any>} 响应数据
   */
  async get(endpoint, params = {}, config = {}) {
    const url = `${this.baseURL}${endpoint}`;
    console.error('🐞 DEBUG: [HTTPClient] GET 请求:', {
      url,
      params: JSON.stringify(params, null, 2),
    });

    try {
      const response = await this.client.get(endpoint, {
        ...config,
        params,
      });
      console.error('🐞 DEBUG: [HTTPClient] GET 响应成功:', {
        status: response.status,
        data: JSON.stringify(response.data, null, 2),
      });
      return response.data;
    } catch (error) {
      console.error('🐞 DEBUG: [HTTPClient] GET 请求失败:', {
        url,
        error: error.message,
        response: error.response?.data,
        status: error.response?.status,
      });
      throw this._handleError(error);
    }
  }

  /**
   * PUT 请求
   * @param {string} endpoint - 端点路径
   * @param {Object} data - 请求数据
   * @param {Object} config - 额外的 axios 配置
   * @returns {Promise<any>} 响应数据
   */
  async put(endpoint, data = {}, config = {}) {
    const url = `${this.baseURL}${endpoint}`;
    console.error('🐞 DEBUG: [HTTPClient] PUT 请求:', {
      url,
      data: JSON.stringify(data, null, 2),
    });

    try {
      const response = await this.client.put(endpoint, data, config);
      console.error('🐞 DEBUG: [HTTPClient] PUT 响应成功:', {
        status: response.status,
        data: JSON.stringify(response.data, null, 2),
      });
      return response.data;
    } catch (error) {
      console.error('🐞 DEBUG: [HTTPClient] PUT 请求失败:', {
        url,
        error: error.message,
        response: error.response?.data,
        status: error.response?.status,
      });
      throw this._handleError(error);
    }
  }

  /**
   * DELETE 请求
   * @param {string} endpoint - 端点路径
   * @param {Object} config - 额外的 axios 配置
   * @returns {Promise<any>} 响应数据
   */
  async delete(endpoint, config = {}) {
    const url = `${this.baseURL}${endpoint}`;
    console.error('🐞 DEBUG: [HTTPClient] DELETE 请求:', { url });

    try {
      const response = await this.client.delete(endpoint, config);
      console.error('🐞 DEBUG: [HTTPClient] DELETE 响应成功:', {
        status: response.status,
        data: JSON.stringify(response.data, null, 2),
      });
      return response.data;
    } catch (error) {
      console.error('🐞 DEBUG: [HTTPClient] DELETE 请求失败:', {
        url,
        error: error.message,
        response: error.response?.data,
        status: error.response?.status,
      });
      throw this._handleError(error);
    }
  }

  /**
   * 处理错误
   * @param {Error} error - axios 错误对象
   * @returns {Error} 处理后的错误对象
   * @private
   */
  _handleError(error) {
    if (error.response) {
      // 服务器返回了错误响应
      const { status, data } = error.response;
      return new Error(
        `HTTP Error ${status}: ${data?.message || data?.error || error.message}`
      );
    } else if (error.request) {
      // 请求已发出但没有收到响应
      return new Error(`Network Error: ${error.message}`);
    } else {
      // 其他错误
      return new Error(`Request Error: ${error.message}`);
    }
  }
}

// 创建并导出默认实例
const httpClient = new HTTPClient();

export default httpClient;
export { HTTPClient };
